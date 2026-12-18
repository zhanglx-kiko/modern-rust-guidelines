"""Isolated consumer verification for reusable templates under `configs/`."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
import tempfile
import tomllib

from . import EXPECTED_DEV_TOOLCHAIN, EXPECTED_EDITION, EXPECTED_MSRV_DECLARATION
from .diagnostics import parse_cargo_json_lines
from .runner import safe_cargo_env

REQUIRED_CONFIG_FILES: tuple[str, ...] = (
    "configs/README.md",
    "configs/cargo/workspace-lints.toml",
    "configs/cargo/member-inherit.toml",
    "configs/cargo/standalone-crate.toml",
    "configs/rustfmt/rustfmt.toml",
    "configs/clippy/README.md",
    "configs/vscode/settings.json",
)


@dataclass(frozen=True)
class ConfigCheckCase:
    name: str
    passed: bool
    summary: str


def check_configs_static(repo_root: Path) -> list[str]:
    """Statically validate TOML/JSON syntax and guardrail settings for all files under `configs/`."""

    errors: list[str] = []
    for rel in REQUIRED_CONFIG_FILES:
        if not (repo_root / rel).is_file():
            errors.append(f"[Configs] Missing required template file: {rel}")

    if errors:
        return errors

    # 1. workspace-lints.toml
    ws_path = repo_root / "configs/cargo/workspace-lints.toml"
    try:
        ws_data = tomllib.loads(ws_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        errors.append(f"[Configs] Invalid TOML in configs/cargo/workspace-lints.toml: {exc}")
        ws_data = {}
    ws = ws_data.get("workspace", {})
    if not isinstance(ws, dict):
        errors.append("[Configs] workspace-lints.toml missing [workspace] table")
    else:
        if str(ws.get("resolver")) != "3":
            errors.append("[Configs] workspace-lints.toml must set resolver = '3'")
        ws_pkg = ws.get("package", {})
        if not isinstance(ws_pkg, dict) or ws_pkg.get("edition") != EXPECTED_EDITION:
            errors.append(f"[Configs] workspace-lints.toml must set edition = {EXPECTED_EDITION!r}")
        if not isinstance(ws_pkg, dict) or ws_pkg.get("rust-version") != EXPECTED_MSRV_DECLARATION:
            errors.append(
                f"[Configs] workspace-lints.toml must set rust-version = {EXPECTED_MSRV_DECLARATION!r}"
            )
        clippy = ws.get("lints", {}).get("clippy", {}) if isinstance(ws.get("lints"), dict) else {}
        if not isinstance(clippy, dict):
            errors.append("[Configs] workspace-lints.toml missing [workspace.lints.clippy]")
        else:
            for lint_name in ("unwrap_used", "expect_used"):
                if clippy.get(lint_name) != "deny":
                    errors.append(
                        f"[Configs] workspace-lints.toml must set clippy.{lint_name} = 'deny'"
                    )
            if "restriction" in clippy:
                errors.append("[Configs] workspace-lints.toml must NOT enable clippy.restriction group")

    # 2. member-inherit.toml
    member_path = repo_root / "configs/cargo/member-inherit.toml"
    try:
        member_data = tomllib.loads(member_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        errors.append(f"[Configs] Invalid TOML in configs/cargo/member-inherit.toml: {exc}")
        member_data = {}
    if member_data.get("lints") != {"workspace": True}:
        errors.append("[Configs] member-inherit.toml must declare [lints] workspace = true")
    m_pkg = member_data.get("package", {})
    if not isinstance(m_pkg, dict) or m_pkg.get("edition") != {"workspace": True}:
        errors.append("[Configs] member-inherit.toml must inherit edition.workspace = true")

    # 3. standalone-crate.toml
    standalone_path = repo_root / "configs/cargo/standalone-crate.toml"
    try:
        standalone_data = tomllib.loads(standalone_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        errors.append(f"[Configs] Invalid TOML in configs/cargo/standalone-crate.toml: {exc}")
        standalone_data = {}
    s_clippy = (
        standalone_data.get("lints", {}).get("clippy", {})
        if isinstance(standalone_data.get("lints"), dict)
        else {}
    )
    for lint_name in ("unwrap_used", "expect_used"):
        if not isinstance(s_clippy, dict) or s_clippy.get(lint_name) != "deny":
            errors.append(
                f"[Configs] standalone-crate.toml must set [lints.clippy] {lint_name} = 'deny'"
            )

    # 4. rustfmt.toml
    fmt_path = repo_root / "configs/rustfmt/rustfmt.toml"
    try:
        fmt_data = tomllib.loads(fmt_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        errors.append(f"[Configs] Invalid TOML in configs/rustfmt/rustfmt.toml: {exc}")
        fmt_data = {}
    if fmt_data.get("edition") != EXPECTED_EDITION or fmt_data.get("style_edition") != EXPECTED_EDITION:
        errors.append(
            f"[Configs] rustfmt.toml must set edition and style_edition to {EXPECTED_EDITION!r}"
        )
    if fmt_data.get("unstable_features") is True:
        errors.append("[Configs] rustfmt.toml must not enable Nightly unstable_features")

    # 5. vscode/settings.json
    vscode_path = repo_root / "configs/vscode/settings.json"
    try:
        vs_data = json.loads(vscode_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"[Configs] Invalid JSON in configs/vscode/settings.json: {exc}")
        vs_data = {}
    expected = {
        "rust-analyzer.check.command": "clippy",
        "rust-analyzer.check.allTargets": True,
        "rust-analyzer.cargo.allTargets": True,
        "rust-analyzer.check.extraArgs": ["--locked", "--", "-D", "warnings"],
        "rust-analyzer.rustfmt.extraArgs": [],
        "[rust]": {"editor.defaultFormatter": "rust-lang.rust-analyzer", "editor.formatOnSave": True},
    }
    if json.dumps(vs_data, sort_keys=True) != json.dumps(expected, sort_keys=True):
        errors.append("[Configs] vscode/settings.json drift in rust-analyzer.check.command, targets, flags or formatting")
    if fmt_data.get("newline_style") != "Unix":
        errors.append("[Configs] rustfmt template must force Unix line endings")

    return errors


def _run_subprocess(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = safe_cargo_env()
    env["CARGO_NET_OFFLINE"] = "true"
    env["RUSTUP_AUTO_INSTALL"] = "0"
    return subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        check=False,
    )


def run_configs_consumer_checks(
    repo_root: Path,
    *,
    toolchain: str = EXPECTED_DEV_TOOLCHAIN,
) -> tuple[list[ConfigCheckCase], list[str]]:
    """Verify shipped `configs/` templates in real isolated consumer Cargo projects.

    Proves:
    1. Workspace template (`workspace-lints.toml` + `member-inherit.toml` + `rustfmt.toml`)
       passes `rustfmt --check` and `cargo clippy -- -D warnings` on compliant code.
    2. The same workspace template REJECTS `.unwrap()` and `.expect()` with exact Clippy
       codes (`clippy::unwrap_used`, `clippy::expect_used`) purely via manifest inheritance
       (no hardcoded `-D clippy::unwrap_used` CLI flags).
    3. Standalone template (`standalone-crate.toml` + `rustfmt.toml`) passes compliant code
       and rejects `.unwrap()` with `clippy::unwrap_used`.
    """

    static_errors = check_configs_static(repo_root)
    if static_errors:
        return [
            ConfigCheckCase(
                name="configs_static_schema",
                passed=False,
                summary=f"FAIL ({len(static_errors)} static error(s))",
            )
        ], static_errors

    cases: list[ConfigCheckCase] = [
        ConfigCheckCase(name="configs_static_schema", passed=True, summary="PASS")
    ]
    errors: list[str] = []

    ws_template = (repo_root / "configs/cargo/workspace-lints.toml").read_text(encoding="utf-8")
    member_template = (repo_root / "configs/cargo/member-inherit.toml").read_text(encoding="utf-8")
    standalone_template = (repo_root / "configs/cargo/standalone-crate.toml").read_text(
        encoding="utf-8"
    )
    rustfmt_template = (repo_root / "configs/rustfmt/rustfmt.toml").read_text(encoding="utf-8")

    compliant_src = (
        "#![forbid(unsafe_code)]\n\n"
        "pub fn parse_positive(raw: &str) -> Result<u32, String> {\n"
        "    let value = raw.trim().parse::<u32>().map_err(|err| err.to_string())?;\n"
        "    if value == 0 {\n"
        "        return Err(\"must be positive\".to_owned());\n"
        "    }\n"
        "    Ok(value)\n"
        "}\n"
    )
    violating_src = (
        "#![forbid(unsafe_code)]\n\n"
        "pub fn bad_unwrap_and_expect(raw: &str) -> u32 {\n"
        "    let a = raw.trim().parse::<u32>().unwrap();\n"
        "    let b = raw.trim().parse::<u32>().expect(\"must parse\");\n"
        "    a.saturating_add(b)\n"
        "}\n"
    )

    def verify_format(root: Path, member: Path, kind: str) -> None:
        # Auto would preserve CRLF. The shipped Unix setting must change the bytes.
        probe = member / "src/lib.rs"
        probe.write_bytes(compliant_src.replace("\n", "\r\n").encode())
        cmd = ["cargo", f"+{toolchain}", "fmt"]
        normalized = _run_subprocess(cmd, member)
        changed = probe.read_bytes() == compliant_src.encode()
        checked = _run_subprocess([*cmd, "--all", "--", "--check"], root)
        passed = normalized.returncode == checked.returncode == 0 and changed
        cases.append(ConfigCheckCase(
            name=f"{kind}_template_rustfmt", passed=passed,
            summary=f"fmt={normalized.returncode}, check={checked.returncode}, CRLF to LF={changed}",
        ))
        if not passed:
            errors.append(f"[Configs] {kind} rustfmt normalization or check failed: "
                          f"{normalized.stderr.strip()} {checked.stderr.strip()}")

    with tempfile.TemporaryDirectory(prefix="mrg-configs-check-") as tmp:
        tmp_root = Path(tmp)

        # --- Case 1 & 2: Workspace consumer using shipped templates ---
        ws_dir = tmp_root / "ws-consumer"
        ok_member = ws_dir / "crates/app-core"
        bad_member = ws_dir / "crates/bad-consumer"
        (ok_member / "src").mkdir(parents=True)
        (bad_member / "src").mkdir(parents=True)

        ws_manifest = ws_template.replace(
            'members = [\n    "crates/app-core",\n]',
            'members = [\n    "crates/app-core",\n    "crates/bad-consumer",\n]',
        )
        (ws_dir / "Cargo.toml").write_text(ws_manifest, encoding="utf-8", newline="\n")
        (ws_dir / "rustfmt.toml").write_text(rustfmt_template, encoding="utf-8", newline="\n")
        (ok_member / "Cargo.toml").write_text(member_template, encoding="utf-8", newline="\n")

        bad_member_manifest = member_template.replace('name = "app-core"', 'name = "bad-consumer"')
        (bad_member / "Cargo.toml").write_text(bad_member_manifest, encoding="utf-8", newline="\n")
        (bad_member / "src/lib.rs").write_text(violating_src, encoding="utf-8", newline="\n")

        verify_format(ws_dir, ok_member, "workspace")

        ok_clippy = _run_subprocess(
            [
                "cargo",
                f"+{toolchain}",
                "clippy",
                "-p",
                "app-core",
                "--all-targets",
                "--message-format=json",
                "--",
                "-D",
                "warnings",
            ],
            ws_dir,
        )
        ok_passed = ok_clippy.returncode == 0
        cases.append(
            ConfigCheckCase(
                name="workspace_template_compliant_clippy",
                passed=ok_passed,
                summary=f"{'PASS' if ok_passed else 'FAIL'} (exit={ok_clippy.returncode})",
            )
        )
        if not ok_passed:
            errors.append(
                f"[Configs] Workspace template rejected compliant crate: {ok_clippy.stderr.strip()}"
            )

        bad_clippy = _run_subprocess(
            [
                "cargo",
                f"+{toolchain}",
                "clippy",
                "-p",
                "bad-consumer",
                "--all-targets",
                "--message-format=json",
                "--",
                "-D",
                "warnings",
            ],
            ws_dir,
        )
        bad_diags = parse_cargo_json_lines(bad_clippy.stdout).diagnostics
        bad_error_codes = {d.code for d in bad_diags if d.level == "error" and d.code}
        bad_ok = (
            bad_clippy.returncode != 0
            and bad_error_codes == {"clippy::unwrap_used", "clippy::expect_used"}
        )
        cases.append(
            ConfigCheckCase(
                name="workspace_template_rejects_unwrap_and_expect",
                passed=bad_ok,
                summary=(
                    f"{'PASS' if bad_ok else 'FAIL'} "
                    f"(exit={bad_clippy.returncode}, codes={sorted(bad_error_codes)})"
                ),
            )
        )
        if not bad_ok:
            errors.append(
                "[Configs] Workspace template failed to reject unwrap_used/expect_used via inheritance: "
                f"exit={bad_clippy.returncode}, codes={sorted(bad_error_codes)}"
            )

        # --- Case 3: Standalone crate template ---
        standalone_dir = tmp_root / "standalone-consumer"
        (standalone_dir / "src").mkdir(parents=True)
        (standalone_dir / "Cargo.toml").write_text(
            standalone_template, encoding="utf-8", newline="\n"
        )
        (standalone_dir / "rustfmt.toml").write_text(
            rustfmt_template, encoding="utf-8", newline="\n"
        )
        verify_format(standalone_dir, standalone_dir, "standalone")

        s_ok_proc = _run_subprocess(
            ["cargo", f"+{toolchain}", "clippy", "--all-targets", "--", "-D", "warnings"],
            standalone_dir,
        )
        s_ok = s_ok_proc.returncode == 0
        cases.append(
            ConfigCheckCase(
                name="standalone_template_compliant_clippy",
                passed=s_ok,
                summary=f"{'PASS' if s_ok else 'FAIL'} (exit={s_ok_proc.returncode})",
            )
        )
        if not s_ok:
            errors.append(
                f"[Configs] Standalone template rejected compliant crate: {s_ok_proc.stderr.strip()}"
            )

        (standalone_dir / "src/lib.rs").write_text(violating_src, encoding="utf-8", newline="\n")
        s_bad_proc = _run_subprocess(
            [
                "cargo",
                f"+{toolchain}",
                "clippy",
                "--all-targets",
                "--message-format=json",
                "--",
                "-D",
                "warnings",
            ],
            standalone_dir,
        )
        s_bad_diags = parse_cargo_json_lines(s_bad_proc.stdout).diagnostics
        s_bad_codes = {d.code for d in s_bad_diags if d.level == "error" and d.code}
        s_bad_ok = (
            s_bad_proc.returncode != 0
            and s_bad_codes == {"clippy::unwrap_used", "clippy::expect_used"}
        )
        cases.append(
            ConfigCheckCase(
                name="standalone_template_rejects_unwrap_and_expect",
                passed=s_bad_ok,
                summary=(
                    f"{'PASS' if s_bad_ok else 'FAIL'} "
                    f"(exit={s_bad_proc.returncode}, codes={sorted(s_bad_codes)})"
                ),
            )
        )
        if not s_bad_ok:
            errors.append(
                "[Configs] Standalone template failed to reject unwrap_used/expect_used: "
                f"exit={s_bad_proc.returncode}, codes={sorted(s_bad_codes)}"
            )

    return cases, errors
