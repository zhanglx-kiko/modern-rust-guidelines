"""Toolchain probing, Cargo/CLI/MSRV command runners, and required Rust test target verification."""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
import os
from pathlib import Path
import re
import subprocess

from . import (
    ECOSYSTEM_MANIFEST,
    EXPECTED_DEV_TOOLCHAIN,
    EXPECTED_MSRV_TOOLCHAIN,
    REQUIRED_ECOSYSTEM_TEST_TARGETS,
    REQUIRED_RUST_TEST_TARGETS,
    RequiredRustTestTarget,
    scheduled_required_rust_test_runs,
)
from .required_cases import REQUIRED_CASES, REQUIRED_DOCS
from .selftest import SelfTestReport, run_unittest_suite

# libtest `--format=pretty --color=never` output patterns verified against this
# repository's pinned toolchains (Rust 1.85.0 MSRV and Rust 1.100.1 dev).
# Note: libtest human-readable output is NOT a permanent cross-version machine protocol;
# toolchain upgrades must re-verify these patterns (see docs/version-policy.md).
LIBTEST_RUNNING_RE = re.compile(r"^running\s+(\d+)\s+tests?$")
LIBTEST_CASE_RE = re.compile(
    r"^test\s+\S+(?: - should panic)?\s+\.\.\.\s+(ok|FAILED|ignored(?:, .*)?)$"
)
LIBTEST_RESULT_RE = re.compile(
    r"^test result:\s+(ok|FAILED)\.\s+(\d+)\s+passed;\s+(\d+)\s+failed;\s+"
    r"(\d+)\s+ignored;\s+(\d+)\s+measured;\s+(\d+)\s+filtered out"
    r"(?:;\s+finished in\s+[0-9.]+s)?$"
)
CARGO_RUNNING_BANNER_RE = re.compile(r"^\s*Running\s+(.+?)\s+\(([^)]+)\)\s*$")

# Normalize Cargo's own terminal formatting ONLY for targeted test subprocesses
# whose `Running <path> (...)` banner and libtest pretty output are parsed.
# Never mutates caller `os.environ` or global Cargo configuration.
REQUIRED_TEST_CARGO_ENV: dict[str, str] = {
    "CARGO_TERM_COLOR": "never",
    "CARGO_TERM_QUIET": "false",
    "CARGO_TERM_VERBOSE": "false",
}


@dataclass(frozen=True)
class CommandResult:
    label: str
    command: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str
    passed: bool
    summary: str


@dataclass(frozen=True)
class RustTestTargetReport:
    toolchain: str
    package: str
    target_name: str
    running_count: int
    passed_count: int
    failed_count: int
    ignored_count: int
    measured_count: int
    filtered_out: int
    returncode: int
    passed: bool
    summary: str
    problems: tuple[str, ...]


def safe_cargo_env() -> dict[str, str]:
    env = os.environ.copy()
    if "CARGO_BUILD_JOBS" not in env:
        half_cpus = max(1, (os.cpu_count() or 2) // 2)
        env["CARGO_BUILD_JOBS"] = str(min(half_cpus, 4))
    return env


def run_cmd(
    label: str,
    args: list[str],
    cwd: Path,
    *,
    expected_exit: int = 0,
    timeout_seconds: int = 180,
    extra_env: dict[str, str] | None = None,
) -> CommandResult:
    env = safe_cargo_env()
    if extra_env:
        env.update(extra_env)
    try:
        proc = subprocess.run(
            args,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
        )
    except FileNotFoundError:
        return CommandResult(
            label=label,
            command=tuple(args),
            returncode=127,
            stdout="",
            stderr=f"Executable not found: {args[0]}",
            passed=False,
            summary=f"FAIL (executable not found: {args[0]})",
        )
    except subprocess.TimeoutExpired:
        return CommandResult(
            label=label,
            command=tuple(args),
            returncode=124,
            stdout="",
            stderr=f"Timed out after {timeout_seconds}s",
            passed=False,
            summary=f"FAIL (timeout after {timeout_seconds}s)",
        )

    passed = proc.returncode == expected_exit
    summary = (
        f"PASS (exit={proc.returncode})"
        if passed
        else f"FAIL (expected exit={expected_exit}, got {proc.returncode})"
    )
    return CommandResult(
        label=label,
        command=tuple(args),
        returncode=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
        passed=passed,
        summary=summary,
    )


def evaluate_libtest_target_output(
    *,
    toolchain: str,
    spec: RequiredRustTestTarget,
    returncode: int,
    stdout: str,
    stderr: str,
    require_running_banner: bool = True,
    case_insensitive: bool | None = None,
) -> RustTestTargetReport:
    """Strictly validate real execution of a single required Rust integration test target.

    Verifies:
    - Cargo exited 0 and executed the exact target binary (`Running <tests/name.rs>` banner),
    - libtest emitted exactly one coherent `running N test(s)` header, matching per-test
      result lines, and one coherent `test result:` summary line (handles CRLF and LF),
    - at least 1 test genuinely executed and passed (rejects 0 tests and 100% ignored,
      while accepting legitimate partial ignore when >= 1 test passes and 0 fail),
    - 0 failures and 0 filtered-out tests.
    """

    ci = (os.name == "nt") if case_insensitive is None else case_insensitive
    problems: list[str] = []

    if returncode != 0:
        problems.append(f"cargo test exited with non-zero status {returncode}")

    norm_stderr = stderr.replace("\r\n", "\n").replace("\r", "\n")
    norm_stdout = stdout.replace("\r\n", "\n").replace("\r", "\n")

    if require_running_banner:
        running_banners: list[str] = []
        for line in norm_stderr.splitlines():
            m_run = CARGO_RUNNING_BANNER_RE.match(line)
            if m_run:
                running_banners.append(m_run.group(1).strip().replace("\\", "/"))

        if len(running_banners) == 0:
            problems.append(
                f"Cargo stderr missing 'Running {spec.pkg_rel_src_path} (...)' execution banner"
            )
        elif len(running_banners) > 1:
            problems.append(
                f"Expected exactly 1 Cargo 'Running' banner for {spec.target_name!r}, "
                f"got {len(running_banners)}: {running_banners}"
            )
        else:
            actual_banner = running_banners[0]
            allowed_banners = (spec.pkg_rel_src_path, spec.rel_src_path)
            if ci:
                banner_ok = actual_banner.lower() in {b.lower() for b in allowed_banners}
            else:
                banner_ok = actual_banner in allowed_banners
            if not banner_ok:
                problems.append(
                    f"Cargo ran unexpected target {actual_banner!r} instead of {spec.pkg_rel_src_path!r}"
                )

    stdout_lines = norm_stdout.splitlines()
    running_matches: list[tuple[int, int]] = []
    result_matches: list[tuple[int, str, int, int, int, int, int]] = []

    for idx, line in enumerate(stdout_lines):
        m_header = LIBTEST_RUNNING_RE.match(line)
        if m_header:
            running_matches.append((idx, int(m_header.group(1))))
        m_res = LIBTEST_RESULT_RE.match(line)
        if m_res:
            result_matches.append(
                (
                    idx,
                    m_res.group(1),
                    int(m_res.group(2)),
                    int(m_res.group(3)),
                    int(m_res.group(4)),
                    int(m_res.group(5)),
                    int(m_res.group(6)),
                )
            )

    running_count = 0
    passed_count = 0
    failed_count = 0
    ignored_count = 0
    measured_count = 0
    filtered_out = 0

    if len(running_matches) != 1:
        problems.append(
            f"Expected exactly 1 libtest 'running N test(s)' header, got {len(running_matches)}"
        )
    if len(result_matches) != 1:
        problems.append(
            f"Expected exactly 1 libtest 'test result:' summary line, got {len(result_matches)}"
        )

    if len(running_matches) == 1 and len(result_matches) == 1:
        run_idx, running_count = running_matches[0]
        (
            res_idx,
            status,
            passed_count,
            failed_count,
            ignored_count,
            measured_count,
            filtered_out,
        ) = result_matches[0]

        if res_idx <= run_idx:
            problems.append("libtest 'test result:' appeared before 'running N test(s)' header")
        else:
            listed_ok = 0
            listed_failed = 0
            listed_ignored = 0
            for body_line in stdout_lines[run_idx + 1 : res_idx]:
                m_case = LIBTEST_CASE_RE.match(body_line)
                if not m_case:
                    continue
                outcome = m_case.group(1)
                if outcome == "ok":
                    listed_ok += 1
                elif outcome == "FAILED":
                    listed_failed += 1
                elif outcome.startswith("ignored"):
                    listed_ignored += 1

            total_accounted = passed_count + failed_count + ignored_count + measured_count
            if running_count != total_accounted:
                problems.append(
                    f"Contradictory libtest counts: running={running_count} vs "
                    f"passed+failed+ignored+measured={total_accounted}"
                )
            if listed_ok != passed_count or listed_failed != failed_count or listed_ignored != ignored_count:
                problems.append(
                    f"Per-test lines (ok={listed_ok}, failed={listed_failed}, ignored={listed_ignored}) "
                    f"do not match summary (passed={passed_count}, failed={failed_count}, ignored={ignored_count})"
                )

        if status != "ok":
            problems.append(f"libtest reported status '{status}' ({failed_count} failed)")
        if failed_count > 0:
            problems.append(f"{failed_count} test(s) failed in target '{spec.target_name}'")
        if filtered_out > 0:
            problems.append(
                f"Unexpected filtered_out={filtered_out} in target '{spec.target_name}'"
            )

        if running_count == 0 or (passed_count == 0 and ignored_count == 0 and failed_count == 0):
            problems.append(
                f"Required test target '{spec.package}::{spec.target_name}' executed 0 tests"
            )
        elif passed_count == 0 and ignored_count > 0 and failed_count == 0:
            problems.append(
                f"Required test target '{spec.package}::{spec.target_name}' had all "
                f"{ignored_count} test(s) ignored (0 passed)"
            )

    passed = len(problems) == 0
    if passed:
        summary = (
            f"PASS (exit={returncode}, target={spec.package}::{spec.target_name}, "
            f"passed={passed_count}, ignored={ignored_count}, failed={failed_count})"
        )
    else:
        summary = (
            f"FAIL (exit={returncode}, target={spec.package}::{spec.target_name}, "
            f"passed={passed_count}, ignored={ignored_count}, failed={failed_count}; "
            + "; ".join(problems)
            + ")"
        )

    return RustTestTargetReport(
        toolchain=toolchain,
        package=spec.package,
        target_name=spec.target_name,
        running_count=running_count,
        passed_count=passed_count,
        failed_count=failed_count,
        ignored_count=ignored_count,
        measured_count=measured_count,
        filtered_out=filtered_out,
        returncode=returncode,
        passed=passed,
        summary=summary,
        problems=tuple(problems),
    )


def run_required_rust_test_targets(
    repo_root: Path,
    toolchain: str,
    targets: tuple[RequiredRustTestTarget, ...] = REQUIRED_RUST_TEST_TARGETS,
    *,
    manifest_path: str | None = None,
) -> list[CommandResult]:
    """Execute each required integration test target explicitly and verify real passing execution.

    Targets with `verify_release=True` are verified in BOTH debug (default) and `--release`
    profiles so build-mode-dependent overflow/conversion semantics are proven in both profiles.
    """

    results: list[CommandResult] = []
    for spec, release_mode in scheduled_required_rust_test_runs(targets):
        cmd = [
            "cargo",
            f"+{toolchain}",
            "test",
        ]
        if manifest_path is not None:
            cmd.extend(["--manifest-path", manifest_path])
        cmd.append("--locked")
        if release_mode:
            cmd.append("--release")
        cmd.extend(
            [
                "--color",
                "never",
                "-p",
                spec.package,
                "--test",
                spec.target_name,
                "--",
                "--format=pretty",
                "--color=never",
            ]
        )
        profile_tag = " [release]" if release_mode else ""
        ws_tag = f"[{manifest_path}] " if manifest_path else ""
        label = f"{ws_tag}required test {spec.package}::{spec.target_name}{profile_tag} (+{toolchain})"
        raw = run_cmd(
            label,
            cmd,
            repo_root,
            expected_exit=0,
            extra_env=REQUIRED_TEST_CARGO_ENV,
        )
        report = evaluate_libtest_target_output(
            toolchain=toolchain,
            spec=spec,
            returncode=raw.returncode,
            stdout=raw.stdout,
            stderr=raw.stderr,
            require_running_banner=True,
        )
        actual = set(re.findall(r"^test (\S+)(?: - should panic)? \.\.\. ok$", raw.stdout, re.M))
        required = REQUIRED_CASES.get(spec.rel_src_path, set())
        missing = required - actual
        ok = bool(required and report.passed and not missing and not report.ignored_count)
        results.append(
            CommandResult(
                label=label,
                command=raw.command,
                returncode=raw.returncode,
                stdout=raw.stdout,
                stderr=raw.stderr,
                passed=ok,
                summary=report.summary if ok else f"FAIL registered={len(required)} missing={sorted(missing)} {report.summary}",
            )
        )
    return results


def run_library_evidence(repo_root: Path, toolchain: str, *, ecosystem: bool = False) -> list[CommandResult]:
    """Check one package and harness at a time so a different crate cannot supply its counts."""
    results = []
    for source, items in REQUIRED_DOCS.items():
        if source.startswith("ecosystem/") != ecosystem:
            continue
        package = Path(source).parents[1].name
        crate = package.replace("-", "_")
        source_lines = (repo_root / source).read_text(encoding="utf-8").splitlines() if (repo_root / source).is_file() else []
        for kind, required in (("--doc", items), ("--lib", REQUIRED_CASES[source])):
            cmd = ["cargo", f"+{toolchain}", "test", "--locked", "--color", "never"]
            if ecosystem:
                cmd += ["--manifest-path", ECOSYSTEM_MANIFEST]
            cmd += ["-p", package, kind, "--", "--format=pretty", "--color=never"]
            label = f"required {package} {kind} (+{toolchain})"
            raw = run_cmd(label, cmd, repo_root, extra_env=REQUIRED_TEST_CARGO_ENV)
            stderr = raw.stderr.replace("\\", "/")
            lines = raw.stdout.splitlines()
            totals = [m.groups() for line in lines if (m := LIBTEST_RESULT_RE.fullmatch(line))]
            headers = [int(m[1]) for line in lines if (m := LIBTEST_RUNNING_RE.fullmatch(line))]
            cases = []
            if kind == "--doc":
                identity = re.findall(r"(?m)^\s*Doc-tests (\S+)\s*$", stderr) == [crate]
                for line in lines:
                    match = re.fullmatch(r"test (.+?) - (.*?)\(line (\d+)\) \.\.\. ok", line.replace("\\", "/"))
                    if not match:
                        continue
                    path, item, number = match.groups()
                    if path not in (source, source.removeprefix("ecosystem/")):
                        continue
                    # `no_run` and `compile_fail` may also print `ok`. Verify the actual opening fence.
                    n = int(number)
                    if 0 < n <= len(source_lines) and re.fullmatch(r"\s*//[/!]\s*```(?:rust)?\s*", source_lines[n-1]):
                        cases.append(item.strip())
            else:
                banners = [m[1] for line in stderr.splitlines() if (m := CARGO_RUNNING_BANNER_RE.match(line))]
                identity = len(banners) == 1 and banners[0] in {"unittests src/lib.rs", f"unittests {source}",
                                                               f"unittests {source.removeprefix('ecosystem/')}"}
                cases = re.findall(r"^test (\S+)(?: - should panic)? \.\.\. ok$", raw.stdout, re.M)
            missing = required - set(cases)
            count = len(cases)
            ok = bool(raw.passed and identity and count and not missing and headers == [count]
                      and totals == [("ok", str(count), "0", "0", "0", "0")])
            summary = (f"PASS passed={count}, failed=0, ignored=0" if ok else
                       f"FAIL identity={identity}, missing={sorted(missing)}, observed={count}, totals={totals}")
            results.append(replace(raw, passed=ok, summary=summary))
    return results


def probe_toolchain(repo_root: Path, toolchain: str, require_lint_tools: bool) -> list[CommandResult]:
    """Verify required toolchain binaries exist and match the requested exact release."""

    checks: list[CommandResult] = []
    rustc_res = run_cmd(f"rustc +{toolchain}", ["rustc", f"+{toolchain}", "-Vv"], repo_root)
    if rustc_res.passed and f"release: {toolchain}" not in rustc_res.stdout:
        rustc_res = CommandResult(
            label=rustc_res.label,
            command=rustc_res.command,
            returncode=rustc_res.returncode,
            stdout=rustc_res.stdout,
            stderr=rustc_res.stderr,
            passed=False,
            summary=f"FAIL (expected release {toolchain}, got: {rustc_res.stdout.splitlines()[:1]})",
        )
    checks.append(rustc_res)

    cargo_res = run_cmd(f"cargo +{toolchain}", ["cargo", f"+{toolchain}", "-V"], repo_root)
    checks.append(cargo_res)

    if require_lint_tools:
        checks.append(
            run_cmd(f"clippy +{toolchain}", ["cargo", f"+{toolchain}", "clippy", "-V"], repo_root)
        )
        checks.append(
            run_cmd(
                f"rustfmt +{toolchain}", ["rustfmt", f"+{toolchain}", "--version"], repo_root
            )
        )
    return checks


def _run_cargo_metadata(
    repo_root: Path,
    toolchain: str,
    label: str,
) -> tuple[CommandResult, dict[str, object] | None]:
    metadata_obj: dict[str, object] | None = None
    meta_res = run_cmd(
        label,
        ["cargo", f"+{toolchain}", "metadata", "--locked", "--no-deps", "--format-version", "1"],
        repo_root,
    )
    if meta_res.passed:
        try:
            loaded = json.loads(meta_res.stdout)
            if isinstance(loaded, dict):
                metadata_obj = loaded
            else:
                meta_res = CommandResult(
                    label=meta_res.label,
                    command=meta_res.command,
                    returncode=meta_res.returncode,
                    stdout=meta_res.stdout,
                    stderr="Invalid metadata JSON: expected top-level object",
                    passed=False,
                    summary="FAIL (invalid metadata JSON: expected object)",
                )
        except json.JSONDecodeError as exc:
            meta_res = CommandResult(
                label=meta_res.label,
                command=meta_res.command,
                returncode=meta_res.returncode,
                stdout=meta_res.stdout,
                stderr=f"Invalid metadata JSON: {exc}",
                passed=False,
                summary=f"FAIL (invalid metadata JSON: {exc})",
            )
    return meta_res, metadata_obj


def run_dev_workspace_checks(
    repo_root: Path,
    toolchain: str = EXPECTED_DEV_TOOLCHAIN,
) -> tuple[list[CommandResult], dict[str, object] | None]:
    """Run metadata, fmt, check, clippy, test, required integration test targets, doctest, doc, and CLI checks."""

    results: list[CommandResult] = []
    meta_res, metadata_obj = _run_cargo_metadata(repo_root, toolchain, "cargo metadata")
    results.append(meta_res)

    commands = (
        ("cargo fmt --check", ["cargo", f"+{toolchain}", "fmt", "--all", "--", "--check"]),
        (
            "cargo check",
            ["cargo", f"+{toolchain}", "check", "--workspace", "--all-targets", "--locked"],
        ),
        (
            "cargo clippy",
            [
                "cargo",
                f"+{toolchain}",
                "clippy",
                "--workspace",
                "--all-targets",
                "--locked",
                "--",
                "-D",
                "warnings",
            ],
        ),
        (
            "cargo test --all-targets",
            ["cargo", f"+{toolchain}", "test", "--workspace", "--all-targets", "--locked"],
        ),
        (
            "cargo test --doc",
            ["cargo", f"+{toolchain}", "test", "--workspace", "--doc", "--locked"],
        ),
        (
            "cargo doc",
            ["cargo", f"+{toolchain}", "doc", "--workspace", "--no-deps", "--locked"],
        ),
    )
    for label, cmd in commands:
        results.append(run_cmd(label, cmd, repo_root))

    # Explicitly verify real non-empty passing execution of each required integration test target (R3-01).
    results.extend(run_required_rust_test_targets(repo_root, toolchain=toolchain))

    results.extend(run_library_evidence(repo_root, toolchain))

    # CLI smoke checks (valid 5, valid 0, invalid abc).
    cli_5 = run_cmd(
        "cli retry-config 5",
        ["cargo", f"+{toolchain}", "run", "--locked", "--quiet", "-p", "retry-config", "--", "5"],
        repo_root,
        expected_exit=0,
    )
    if cli_5.passed and cli_5.stdout.strip() != "retries=5":
        cli_5 = CommandResult(
            label=cli_5.label,
            command=cli_5.command,
            returncode=cli_5.returncode,
            stdout=cli_5.stdout,
            stderr=cli_5.stderr,
            passed=False,
            summary=f"FAIL (expected stdout 'retries=5', got {cli_5.stdout!r})",
        )
    results.append(cli_5)

    cli_0 = run_cmd(
        "cli retry-config 0",
        ["cargo", f"+{toolchain}", "run", "--locked", "--quiet", "-p", "retry-config", "--", "0"],
        repo_root,
        expected_exit=0,
    )
    if cli_0.passed and cli_0.stdout.strip() != "retries=0":
        cli_0 = CommandResult(
            label=cli_0.label,
            command=cli_0.command,
            returncode=cli_0.returncode,
            stdout=cli_0.stdout,
            stderr=cli_0.stderr,
            passed=False,
            summary=f"FAIL (expected stdout 'retries=0', got {cli_0.stdout!r})",
        )
    results.append(cli_0)

    cli_abc = run_cmd(
        "cli retry-config abc",
        ["cargo", f"+{toolchain}", "run", "--locked", "--quiet", "-p", "retry-config", "--", "abc"],
        repo_root,
        expected_exit=2,
    )
    if cli_abc.passed:
        if (
            cli_abc.stdout.strip() != ""
            or "InvalidFormat" not in cli_abc.stderr
            or "panicked" in cli_abc.stderr
            or "retries=" in cli_abc.stderr
        ):
            cli_abc = CommandResult(
                label=cli_abc.label,
                command=cli_abc.command,
                returncode=cli_abc.returncode,
                stdout=cli_abc.stdout,
                stderr=cli_abc.stderr,
                passed=False,
                summary=(
                    f"FAIL (unexpected CLI failure output: stdout={cli_abc.stdout!r}, "
                    f"stderr={cli_abc.stderr!r})"
                ),
            )
    results.append(cli_abc)

    return results, metadata_obj


def run_msrv_checks(
    repo_root: Path,
    msrv_toolchain: str = EXPECTED_MSRV_TOOLCHAIN,
) -> tuple[list[CommandResult], dict[str, object] | None]:
    """Run independent real MSRV verification (metadata, check, tests, required targets, doctests)."""

    results = probe_toolchain(repo_root, msrv_toolchain, require_lint_tools=False)
    if not all(r.passed for r in results):
        return results, None

    meta_res, metadata_obj = _run_cargo_metadata(
        repo_root,
        msrv_toolchain,
        f"MSRV {msrv_toolchain} cargo metadata",
    )
    results.append(meta_res)

    commands = (
        (
            f"MSRV {msrv_toolchain} cargo check",
            ["cargo", f"+{msrv_toolchain}", "check", "--workspace", "--all-targets", "--locked"],
        ),
        (
            f"MSRV {msrv_toolchain} cargo test --all-targets",
            ["cargo", f"+{msrv_toolchain}", "test", "--workspace", "--all-targets", "--locked"],
        ),
        (
            f"MSRV {msrv_toolchain} cargo test --doc",
            ["cargo", f"+{msrv_toolchain}", "test", "--workspace", "--doc", "--locked"],
        ),
    )
    for label, cmd in commands:
        results.append(run_cmd(label, cmd, repo_root))

    # Independently verify required integration test targets execute and pass on MSRV (R3-01).
    results.extend(run_required_rust_test_targets(repo_root, toolchain=msrv_toolchain))

    results.extend(run_library_evidence(repo_root, msrv_toolchain))
    return results, metadata_obj


def run_ecosystem_checks(
    repo_root: Path,
    *,
    dev_toolchain: str = EXPECTED_DEV_TOOLCHAIN,
    msrv_toolchain: str = EXPECTED_MSRV_TOOLCHAIN,
) -> list[CommandResult]:
    """Run isolated ecosystem workspace checks (`ecosystem/Cargo.toml`) on dev and MSRV toolchains."""

    results: list[CommandResult] = []
    dev_probes = probe_toolchain(repo_root, dev_toolchain, require_lint_tools=True)
    results.extend(dev_probes)
    if not all(r.passed for r in dev_probes):
        return results

    dev_commands = (
        ("ecosystem check", ["cargo", f"+{dev_toolchain}", "check", "--manifest-path", ECOSYSTEM_MANIFEST,
                             "--workspace", "--all-targets", "--locked"]),
        ("ecosystem doc", ["cargo", f"+{dev_toolchain}", "doc", "--manifest-path", ECOSYSTEM_MANIFEST,
                           "--workspace", "--no-deps", "--locked"]),
        (
            "ecosystem fmt --check",
            [
                "cargo",
                f"+{dev_toolchain}",
                "fmt",
                "--manifest-path",
                ECOSYSTEM_MANIFEST,
                "--all",
                "--",
                "--check",
            ],
        ),
        (
            "ecosystem clippy",
            [
                "cargo",
                f"+{dev_toolchain}",
                "clippy",
                "--manifest-path",
                ECOSYSTEM_MANIFEST,
                "--workspace",
                "--all-targets",
                "--locked",
                "--",
                "-D",
                "warnings",
            ],
        ),
        (
            "ecosystem test --all-targets",
            [
                "cargo",
                f"+{dev_toolchain}",
                "test",
                "--manifest-path",
                ECOSYSTEM_MANIFEST,
                "--workspace",
                "--all-targets",
                "--locked",
            ],
        ),
        (
            "ecosystem test --doc",
            [
                "cargo",
                f"+{dev_toolchain}",
                "test",
                "--manifest-path",
                ECOSYSTEM_MANIFEST,
                "--workspace",
                "--doc",
                "--locked",
            ],
        ),
    )
    for label, cmd in dev_commands:
        results.append(run_cmd(label, cmd, repo_root, timeout_seconds=300))

    results.extend(
        run_required_rust_test_targets(
            repo_root,
            toolchain=dev_toolchain,
            targets=REQUIRED_ECOSYSTEM_TEST_TARGETS,
            manifest_path=ECOSYSTEM_MANIFEST,
        )
    )

    results.extend(run_library_evidence(repo_root, dev_toolchain, ecosystem=True))
    msrv_probes = probe_toolchain(repo_root, msrv_toolchain, require_lint_tools=False)
    results.extend(msrv_probes)
    if not all(r.passed for r in msrv_probes):
        return results

    msrv_commands = (
        (
            f"ecosystem MSRV {msrv_toolchain} check",
            [
                "cargo",
                f"+{msrv_toolchain}",
                "check",
                "--manifest-path",
                ECOSYSTEM_MANIFEST,
                "--workspace",
                "--all-targets",
                "--locked",
            ],
        ),
        (
            f"ecosystem MSRV {msrv_toolchain} test --all-targets",
            [
                "cargo",
                f"+{msrv_toolchain}",
                "test",
                "--manifest-path",
                ECOSYSTEM_MANIFEST,
                "--workspace",
                "--all-targets",
                "--locked",
            ],
        ),
        (
            f"ecosystem MSRV {msrv_toolchain} test --doc",
            [
                "cargo",
                f"+{msrv_toolchain}",
                "test",
                "--manifest-path",
                ECOSYSTEM_MANIFEST,
                "--workspace",
                "--doc",
                "--locked",
            ],
        ),
    )
    for label, cmd in msrv_commands:
        results.append(run_cmd(label, cmd, repo_root, timeout_seconds=300))

    results.extend(
        run_required_rust_test_targets(
            repo_root,
            toolchain=msrv_toolchain,
            targets=REQUIRED_ECOSYSTEM_TEST_TARGETS,
            manifest_path=ECOSYSTEM_MANIFEST,
        )
    )
    results.extend(run_library_evidence(repo_root, msrv_toolchain, ecosystem=True))
    return results


def run_python_self_tests(repo_root: Path) -> SelfTestReport:
    """Run unittest suite under scripts/tests via structured unittest APIs."""

    return run_unittest_suite(
        repo_root / "scripts/tests",
        top_level_dir=repo_root / "scripts/tests",
        required_modules=("test_diagnostics", "test_manual_and_repo", "test_selftest_runner",
                          "test_ssot_and_derivations", "test_workspace_runner", "test_release_contracts"),
        verbosity=2,
    )
