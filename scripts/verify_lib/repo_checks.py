"""Repository file discovery, encoding/LF checks, license & full workspace/fixture lint validation."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import re
import tomllib

from . import (
    ECOSYSTEM_MANIFEST,
    EXPECTED_APACHE_2_LICENSE_SHA256,
    EXPECTED_DEV_TOOLCHAIN,
    EXPECTED_EDITION,
    EXPECTED_LICENSE,
    EXPECTED_MANUAL_VERSION,
    EXPECTED_MSRV_DECLARATION,
    EXPECTED_RESOLVER,
    FIXTURE_PACKAGE_SPECS,
    MANUAL_FILENAME,
    REQUIRED_ECOSYSTEM_MEMBERS,
    REQUIRED_ECOSYSTEM_TEST_TARGETS,
    REQUIRED_RUST_TEST_TARGETS,
    REQUIRED_WORKSPACE_MEMBERS,
    RequiredRustTestTarget,
)
from .diagnostics import paths_equal

EXCLUDED_DIRS = frozenset(
    {
        ".git",
        "target",
        "__pycache__",
        ".pytest_cache",
        ".venv",
        "node_modules",
    }
)

BINARY_EXTS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".pdf",
        ".zip",
        ".gz",
        ".exe",
        ".dll",
        ".pdb",
        ".rlib",
    }
)

CRLF_EXTS = frozenset({".bat", ".cmd"})

REQUIRED_FILES = (
    "LICENSE",
    "AGENTS.md",
    "README.md",
    "README_EN.md",
    "CONTRIBUTING.md",
    "CHANGELOG.md",
    MANUAL_FILENAME,
    "Cargo.toml",
    "Cargo.lock",
    "rust-toolchain.toml",
    "rustfmt.toml",
    ".gitattributes",
    ".gitignore",
    "ai/AGENTS.md",
    "configs/README.md",
    "configs/cargo/workspace-lints.toml",
    "configs/cargo/member-inherit.toml",
    "configs/cargo/standalone-crate.toml",
    "configs/rustfmt/rustfmt.toml",
    "configs/clippy/README.md",
    "configs/vscode/settings.json",
    "docs/version-policy.md",
    "docs/project-architecture.md",
    "docs/ide-integration.md",
    "docs/verification.md",
    "docs/i18n/rules-en.json",
    "ecosystem/Cargo.toml",
    "ecosystem/Cargo.lock",
    "ecosystem/README.md",
    "ecosystem/async-lifecycle/Cargo.toml",
    "ecosystem/async-lifecycle/src/lib.rs",
    "ecosystem/async-lifecycle/tests/async-lifecycle.rs",
    "ecosystem/serde-contract/Cargo.toml",
    "ecosystem/serde-contract/src/lib.rs",
    "ecosystem/serde-contract/tests/serde-contract.rs",
    "skills/README.md",
    "skills/modern-rust-guidelines/SKILL.md",
    "skills/modern-rust-guidelines/references/00-rule-index.md",
    "site/package.json",
    "site/package-lock.json",
    "site/.vitepress/config.mts",
    "site/.vitepress/search-tokenizer.mjs",
    "site/.vitepress/generated-sidebar.mjs",
    "site/scripts/verify-site.mjs",
    "site/scripts/pages.mjs",
    "site/scripts/browser.mjs",
    "site/.vitepress/theme/languages.ts",
    "scripts/generated-files.json",
    "scripts/verify_lib/required_cases.py",
    "site/en/rule-reference.md",
    "examples/retry-config/Cargo.toml",
    "examples/retry-config/src/lib.rs",
    "examples/retry-config/src/main.rs",
    "examples/retry-config/tests/contract.rs",
    "examples/retry-config/tests/cli.rs",
    "examples/label-catalog/Cargo.toml",
    "examples/label-catalog/src/lib.rs",
    "examples/label-catalog/tests/ownership.rs",
    "examples/label-catalog/tests/text-and-collections.rs",
    "examples/quota-ledger/Cargo.toml",
    "examples/quota-ledger/src/lib.rs",
    "examples/quota-ledger/tests/numeric-conversion.rs",
    "examples/quota-ledger/tests/numeric-overflow.rs",
    "examples/state-gate/Cargo.toml",
    "examples/state-gate/src/lib.rs",
    "examples/state-gate/tests/concurrency.rs",
    "fixtures/ownership/ok_borrow_read/Cargo.toml",
    "fixtures/ownership/ok_borrow_read/src/lib.rs",
    "fixtures/ownership/err_move_use_after_move/Cargo.toml",
    "fixtures/ownership/err_move_use_after_move/src/lib.rs",
    "fixtures/ownership/ok_borrow_then_update/Cargo.toml",
    "fixtures/ownership/ok_borrow_then_update/src/lib.rs",
    "fixtures/ownership/err_conflicting_borrow/Cargo.toml",
    "fixtures/ownership/err_conflicting_borrow/src/lib.rs",
    "fixtures/ownership/ok_return_owned_or_borrowed/Cargo.toml",
    "fixtures/ownership/ok_return_owned_or_borrowed/src/lib.rs",
    "fixtures/ownership/err_return_local_reference/Cargo.toml",
    "fixtures/ownership/err_return_local_reference/src/lib.rs",
    "fixtures/ownership/ok_independent_key_lifetime/Cargo.toml",
    "fixtures/ownership/ok_independent_key_lifetime/src/lib.rs",
    "fixtures/ownership/err_overconstrained_key_lifetime/Cargo.toml",
    "fixtures/ownership/err_overconstrained_key_lifetime/src/lib.rs",
    "fixtures/error_handling/ok_result_propagation/Cargo.toml",
    "fixtures/error_handling/ok_result_propagation/src/lib.rs",
    "fixtures/error_handling/err_unwrap_used/Cargo.toml",
    "fixtures/error_handling/err_unwrap_used/src/lib.rs",
    "fixtures/error_handling/err_expect_used/Cargo.toml",
    "fixtures/error_handling/err_expect_used/src/lib.rs",
    "fixtures/semantic/bad_default_fallback/Cargo.toml",
    "fixtures/semantic/bad_default_fallback/src/lib.rs",
    "fixtures/semantic/bad_default_fallback/src/main.rs",
    "scripts/verify.py",
    "scripts/generate.py",
    "scripts/verify_lib/selftest.py",
    "scripts/verify_lib/generator.py",
    "scripts/verify_lib/configs_check.py",
    ".github/workflows/verify.yml",
)

CORE_MARKDOWN_FILES = [
    "AGENTS.md",
    "README.md",
    "README_EN.md",
    "CONTRIBUTING.md",
    "CHANGELOG.md",
    "ai/AGENTS.md",
    "configs/README.md",
    "configs/clippy/README.md",
    "docs/version-policy.md",
    "docs/project-architecture.md",
    "docs/ide-integration.md",
    "docs/verification.md",
    "ecosystem/README.md",
    "skills/README.md",
    "skills/modern-rust-guidelines/SKILL.md",
    MANUAL_FILENAME,
]

PERSONAL_PATH_RE = re.compile(r"(?:[A-Za-z]:\\(?:Users|code)\\|/Users/[A-Za-z0-9._-]+/)")
FORBIDDEN_ALLOW_RE = re.compile(
    r"#!?\s*\[\s*allow\s*\(\s*(?:warnings|clippy::all|clippy::unwrap_used|clippy::expect_used)\s*\)\s*\]"
)

STALE_LICENSE_PHRASES = (
    "许可拟采用",
    "尚待维护者正式确认",
    "待项目维护者确认后正式添加",
    "请勿擅自添加 `LICENSE`",
    "未确认的 `license` 字段",
)

STALE_ENV_PHRASES = (
    "例如本机全局 `stable` 仍停留在 `1.99.1`",
)

APACHE_2_REQUIRED_MARKERS = (
    "Apache License",
    "Version 2.0, January 2004",
    "http://www.apache.org/licenses/",
    "END OF TERMS AND CONDITIONS",
    "APPENDIX: How to apply the Apache License to your work.",
)


@dataclass(frozen=True)
class RepoCheckReport:
    checked_text_files: int
    workspace_members: tuple[str, ...]
    errors: tuple[str, ...]


def discover_repo_files(repo_root: Path) -> list[Path]:
    """Discover all repository files on disk (including untracked files before first commit)."""

    discovered: list[Path] = []
    for current_dir, dirnames, filenames in os.walk(repo_root):
        rel_dir = Path(current_dir).relative_to(repo_root)
        pruned: list[str] = []
        for d in sorted(dirnames):
            if d in EXCLUDED_DIRS:
                continue
            if rel_dir == Path(".codex") and d == "tmp":
                continue
            if rel_dir == Path("site/.vitepress") and d in ("cache", "dist"):
                continue
            pruned.append(d)
        dirnames[:] = pruned

        for fname in sorted(filenames):
            if fname.endswith((".pyc", ".pyo", ".rs.bk")):
                continue
            discovered.append(Path(current_dir) / fname)
    return discovered


def check_text_encoding_and_eol(repo_root: Path) -> tuple[int, list[str]]:
    """Verify UTF-8 without BOM, LF line endings (except .bat/.cmd), and final newline."""

    errors: list[str] = []
    checked = 0
    for file_path in discover_repo_files(repo_root):
        rel = file_path.relative_to(repo_root).as_posix()
        ext = file_path.suffix.lower()
        if ext in BINARY_EXTS:
            continue

        raw = file_path.read_bytes()
        if len(raw) >= 2 and raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
            errors.append(f"[Encoding] UTF-16 BOM detected: {rel}")
            continue
        if b"\x00" in raw[:8192]:
            continue

        checked += 1
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"[Encoding] UTF-8 BOM detected: {rel}")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            errors.append(f"[Encoding] Invalid UTF-8 encoding: {rel}")
            continue

        if ext not in CRLF_EXTS and "\r" in text:
            errors.append(f"[EOL] CR character detected in LF-only file: {rel}")
        if len(text) > 0 and not text.endswith("\n"):
            errors.append(f"[EOF] Missing trailing newline: {rel}")

    return checked, errors


def _lint_level(entry: object) -> str | None:
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        level = entry.get("level")
        if isinstance(level, str):
            return level
    return None


def check_required_files(repo_root: Path) -> list[str]:
    errors: list[str] = []
    for rel in REQUIRED_FILES:
        if not (repo_root / rel).is_file():
            errors.append(f"[Files] Required file missing: {rel}")
    return errors


def check_license_file(repo_root: Path) -> list[str]:
    """Verify root LICENSE exists and matches the verified Apache License 2.0 SHA-256 baseline."""

    errors: list[str] = []
    license_path = repo_root / "LICENSE"
    if not license_path.is_file():
        return ["[License] Missing root LICENSE file (Apache License 2.0)"]

    raw = license_path.read_bytes()
    actual_sha256 = hashlib.sha256(raw).hexdigest()
    if actual_sha256 != EXPECTED_APACHE_2_LICENSE_SHA256:
        errors.append(
            "[License] Root LICENSE SHA-256 mismatch against verified Apache-2.0 baseline: "
            f"expected {EXPECTED_APACHE_2_LICENSE_SHA256}, got {actual_sha256}"
        )

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        errors.append("[License] Root LICENSE is not valid UTF-8")
        return errors

    for marker in APACHE_2_REQUIRED_MARKERS:
        if marker not in text:
            errors.append(f"[License] Root LICENSE missing standard Apache-2.0 text marker: {marker!r}")
    if len(text.splitlines()) < 190:
        errors.append(
            f"[License] Root LICENSE appears truncated ({len(text.splitlines())} lines; expected full Apache-2.0 text)"
        )
    return errors


def _check_inherited_package_manifest(
    *,
    repo_root: Path,
    rel_dir: str,
    label: str,
    expected_pkg_name: str | None = None,
    expected_lib_name: str | None = None,
    expected_lib_src: str | None = None,
    expected_bin_name: str | None = None,
    require_unsafe_forbid: bool = False,
) -> list[str]:
    """Validate package inheritance (publish, edition, rust-version, license, lints) and targets."""

    errors: list[str] = []
    pkg_dir = repo_root / rel_dir
    manifest_rel = f"{rel_dir}/Cargo.toml"
    manifest_path = pkg_dir / "Cargo.toml"
    if not manifest_path.is_file():
        return [f"[{label}] Manifest missing: {manifest_rel}"]

    try:
        manifest = tomllib.loads(manifest_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        return [f"[{label}] Invalid TOML in {manifest_rel}: {exc}"]

    pkg = manifest.get("package")
    if not isinstance(pkg, dict):
        return [f"[{label}] {manifest_rel} missing [package] table"]

    if expected_pkg_name is not None and pkg.get("name") != expected_pkg_name:
        errors.append(
            f"[{label}] {manifest_rel} package.name must be {expected_pkg_name!r}, "
            f"got {pkg.get('name')!r}"
        )

    if pkg.get("publish") is not False:
        errors.append(f"[{label}] {manifest_rel} must set publish = false")
    if pkg.get("edition") != {"workspace": True}:
        errors.append(f"[{label}] {manifest_rel} must inherit edition.workspace = true")
    if pkg.get("rust-version") != {"workspace": True}:
        errors.append(f"[{label}] {manifest_rel} must inherit rust-version.workspace = true")
    if pkg.get("license") != {"workspace": True}:
        errors.append(
            f"[{label}] {manifest_rel} must inherit license.workspace = true "
            f"(got {pkg.get('license')!r})"
        )

    lints = manifest.get("lints")
    if lints != {"workspace": True}:
        errors.append(
            f"[{label}] {manifest_rel} must enable [lints] workspace = true (got {lints!r})"
        )

    # Validate expected target paths so swapped [lib] / [[bin]] paths cannot bypass checks.
    if expected_lib_src is not None:
        lib_table = manifest.get("lib")
        if lib_table is not None:
            if not isinstance(lib_table, dict):
                errors.append(f"[{label}] {manifest_rel} has malformed [lib] table")
            else:
                if "path" in lib_table and str(lib_table["path"]).replace("\\", "/") != expected_lib_src:
                    errors.append(
                        f"[{label}] {manifest_rel} [lib].path must be {expected_lib_src!r}, "
                        f"got {lib_table['path']!r}"
                    )
                if expected_lib_name is not None and "name" in lib_table and lib_table["name"] != expected_lib_name:
                    errors.append(
                        f"[{label}] {manifest_rel} [lib].name must be {expected_lib_name!r}, "
                        f"got {lib_table['name']!r}"
                    )
        if not (pkg_dir / expected_lib_src).is_file():
            errors.append(f"[{label}] Missing expected library source file: {rel_dir}/{expected_lib_src}")

    if expected_bin_name is not None:
        if not (pkg_dir / "src/main.rs").is_file():
            errors.append(f"[{label}] Missing expected binary source file: {rel_dir}/src/main.rs")
        bins = manifest.get("bin")
        if bins is not None:
            if not isinstance(bins, list) or not any(
                isinstance(b, dict)
                and b.get("name", expected_bin_name) == expected_bin_name
                and str(b.get("path", "src/main.rs")).replace("\\", "/") == "src/main.rs"
                for b in bins
            ):
                errors.append(
                    f"[{label}] {manifest_rel} [[bin]] must target {expected_bin_name!r} at 'src/main.rs'"
                )

    for rs_file in sorted(pkg_dir.rglob("*.rs")):
        rs_text = rs_file.read_text(encoding="utf-8")
        rel_rs = rs_file.relative_to(repo_root).as_posix()
        if FORBIDDEN_ALLOW_RE.search(rs_text):
            errors.append(f"[Rust] Forbidden lint suppression attribute in {rel_rs}")

    if require_unsafe_forbid:
        for root_rs in ("src/lib.rs", "src/main.rs"):
            candidate = pkg_dir / root_rs
            if candidate.is_file():
                content = candidate.read_text(encoding="utf-8")
                if "#![forbid(unsafe_code)]" not in content and "#![deny(unsafe_code)]" not in content:
                    errors.append(
                        f"[Rust] Baseline sample {rel_dir}/{root_rs} must restrict unsafe_code"
                    )

    return errors


def check_required_rust_test_target_manifest(
    repo_root: Path,
    spec: RequiredRustTestTarget,
) -> list[str]:
    """Statically check whether a required Rust integration test target is active in Cargo.toml.

    Accurately reflects Cargo's target discovery rules for this repository:
    - `autotests` defaults to `true` (auto-discovers `tests/<name>.rs`).
    - `autotests = false` is valid ONLY when an equivalent explicit `[[test]]`
      table declares the required target name, source path, `test = true`,
      `harness = true`, and no gating `required-features`.
    """

    errors: list[str] = []
    manifest_rel = f"{spec.member_dir}/Cargo.toml"
    manifest_path = repo_root / manifest_rel
    src_path = repo_root / spec.rel_src_path

    if not src_path.is_file():
        errors.append(
            f"[TestTarget] Missing required integration test source file: {spec.rel_src_path}"
        )
    if not manifest_path.is_file():
        errors.append(f"[TestTarget] Missing manifest for required test target: {manifest_rel}")
        return errors

    try:
        manifest = tomllib.loads(manifest_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        return [f"[TestTarget] Invalid TOML in {manifest_rel}: {exc}"]

    pkg = manifest.get("package")
    if not isinstance(pkg, dict):
        return [f"[TestTarget] {manifest_rel} missing [package] table"]

    if pkg.get("name") != spec.package:
        errors.append(
            f"[TestTarget] {manifest_rel} package.name is {pkg.get('name')!r}, "
            f"expected {spec.package!r} for required test target {spec.target_name!r}"
        )

    autotests = pkg.get("autotests", True)
    if not isinstance(autotests, bool):
        errors.append(
            f"[TestTarget] {manifest_rel} package.autotests must be boolean, got {autotests!r}"
        )
        return errors

    raw_tests = manifest.get("test")
    explicit_tests: list[dict[str, object]] = []
    if raw_tests is not None:
        if not isinstance(raw_tests, list) or not all(isinstance(t, dict) for t in raw_tests):
            errors.append(f"[TestTarget] {manifest_rel} has malformed [[test]] definition")
            return errors
        explicit_tests = raw_tests

    expected_pkg_src = spec.pkg_rel_src_path
    matching_by_name = [t for t in explicit_tests if t.get("name") == spec.target_name]
    if matching_by_name:
        if len(matching_by_name) > 1:
            errors.append(
                f"[TestTarget] {manifest_rel} declares duplicate [[test]] entries named {spec.target_name!r}"
            )
        entry = matching_by_name[0]
        raw_path = entry.get("path", expected_pkg_src)
        norm_path = str(raw_path).replace("\\", "/")
        if norm_path != expected_pkg_src:
            errors.append(
                f"[TestTarget] {manifest_rel} [[test]] {spec.target_name!r} path is {norm_path!r}, "
                f"expected {expected_pkg_src!r}"
            )
        if entry.get("test", True) is not True:
            errors.append(
                f"[TestTarget] {manifest_rel} [[test]] {spec.target_name!r} disables test execution (test = false)"
            )
        if entry.get("harness", True) is not True:
            errors.append(
                f"[TestTarget] {manifest_rel} [[test]] {spec.target_name!r} disables standard libtest harness (harness = false)"
            )
        req_features = entry.get("required-features")
        if req_features:
            errors.append(
                f"[TestTarget] {manifest_rel} [[test]] {spec.target_name!r} must not set required-features ({req_features!r})"
            )
        return errors

    # No explicit [[test]] with `spec.target_name`.
    if not autotests:
        errors.append(
            f"[TestTarget] {manifest_rel} disables test auto-discovery (autotests = false) "
            f"without an equivalent explicit [[test]] target {spec.target_name!r} at {expected_pkg_src!r}"
        )
        return errors

    # Under autotests = true, an explicit [[test]] claiming the same source file under a different
    # name prevents Cargo from auto-discovering `spec.target_name`.
    for entry in explicit_tests:
        raw_path = entry.get("path")
        if isinstance(raw_path, str) and raw_path.replace("\\", "/") == expected_pkg_src:
            errors.append(
                f"[TestTarget] {manifest_rel} redirects {expected_pkg_src!r} to test target "
                f"{entry.get('name')!r}, hiding required target {spec.target_name!r}"
            )

    return errors


def load_workspace_members(repo_root: Path) -> tuple[tuple[str, ...], list[str]]:
    """Read and validate `[workspace].members` from root Cargo.toml.

    Shared by both `--rules` and standalone `--workspace` / `--msrv` runs so no
    phase depends on `--rules` having run first.
    """

    root_cargo_path = repo_root / "Cargo.toml"
    if not root_cargo_path.is_file():
        return (), ["[Cargo] Missing root Cargo.toml"]

    try:
        root_cargo = tomllib.loads(root_cargo_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        return (), [f"[Cargo] Invalid root Cargo.toml: {exc}"]

    workspace = root_cargo.get("workspace")
    if not isinstance(workspace, dict):
        return (), ["[Cargo] Root Cargo.toml missing [workspace] table"]

    errors: list[str] = []
    members: list[str] = []
    raw_members = workspace.get("members")
    if not isinstance(raw_members, list) or not raw_members:
        errors.append("[Cargo] workspace.members must be a non-empty list")
    else:
        members = [str(m) for m in raw_members]
        norm_members = {m.replace("\\", "/") for m in members}
        for req_member in REQUIRED_WORKSPACE_MEMBERS:
            if req_member not in norm_members:
                errors.append(f"[Cargo] workspace.members must include {req_member!r}")
        for member in members:
            norm = member.replace("\\", "/")
            if norm.startswith("fixtures/"):
                errors.append(
                    f"[Cargo] Intentional violation fixture must not be in workspace.members: {member}"
                )

    return tuple(members), errors


def check_workspace_and_toolchain_config(repo_root: Path) -> tuple[tuple[str, ...], list[str]]:
    """Verify root Cargo.toml, all workspace members, all fixtures lint/license inheritance, and toolchain configs."""

    errors: list[str] = []
    members: list[str] = []

    root_cargo_path = repo_root / "Cargo.toml"
    if not root_cargo_path.is_file():
        return (), ["[Cargo] Missing root Cargo.toml"]

    try:
        root_cargo = tomllib.loads(root_cargo_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        return (), [f"[Cargo] Invalid root Cargo.toml: {exc}"]

    if "package" in root_cargo:
        errors.append("[Cargo] Root Cargo.toml should be a virtual workspace without [package]")

    workspace = root_cargo.get("workspace")
    if not isinstance(workspace, dict):
        errors.append("[Cargo] Root Cargo.toml missing [workspace] table")
        return (), errors

    resolver = workspace.get("resolver")
    if str(resolver) != EXPECTED_RESOLVER:
        errors.append(
            f"[Cargo] Expected workspace.resolver = {EXPECTED_RESOLVER!r}, got {resolver!r}"
        )

    loaded_members, member_errors = load_workspace_members(repo_root)
    members = list(loaded_members)
    errors.extend(member_errors)

    ws_pkg = workspace.get("package")
    if not isinstance(ws_pkg, dict):
        errors.append("[Cargo] Root Cargo.toml missing [workspace.package]")
    else:
        if ws_pkg.get("edition") != EXPECTED_EDITION:
            errors.append(
                f"[Cargo] Expected workspace.package.edition = {EXPECTED_EDITION!r}, "
                f"got {ws_pkg.get('edition')!r}"
            )
        if ws_pkg.get("rust-version") != EXPECTED_MSRV_DECLARATION:
            errors.append(
                f"[Cargo] Expected workspace.package.rust-version = {EXPECTED_MSRV_DECLARATION!r}, "
                f"got {ws_pkg.get('rust-version')!r}"
            )
        if ws_pkg.get("license") != EXPECTED_LICENSE:
            errors.append(
                f"[Cargo] Expected workspace.package.license = {EXPECTED_LICENSE!r}, "
                f"got {ws_pkg.get('license')!r}"
            )

    ws_lints = workspace.get("lints")
    if not isinstance(ws_lints, dict):
        errors.append("[Cargo] Root Cargo.toml missing [workspace.lints]")
    else:
        if "rust" not in ws_lints or not isinstance(ws_lints.get("rust"), dict):
            errors.append("[Cargo] Root Cargo.toml missing [workspace.lints.rust]")
        clippy_lints = ws_lints.get("clippy")
        if not isinstance(clippy_lints, dict):
            errors.append("[Cargo] Root Cargo.toml missing [workspace.lints.clippy]")
        else:
            for lint_name in ("unwrap_used", "expect_used"):
                level = _lint_level(clippy_lints.get(lint_name))
                if level != "deny":
                    errors.append(
                        f"[Cargo] workspace.lints.clippy.{lint_name} must be 'deny', got {level!r}"
                    )

    # Validate every formal workspace member.
    for member in members:
        errors.extend(
            _check_inherited_package_manifest(
                repo_root=repo_root,
                rel_dir=member,
                label="Cargo",
                require_unsafe_forbid=True,
            )
        )

    # Validate required Rust integration test target declarations in member manifests (R3-01).
    for test_spec in REQUIRED_RUST_TEST_TARGETS:
        errors.extend(check_required_rust_test_target_manifest(repo_root, test_spec))

    # Validate every fixture crate manifest (R1-02: all fixtures must inherit workspace lints,
    # edition, rust-version, license, and preserve authoritative package/target identity).
    for rel_dir, pkg_name, lib_name, lib_src, bin_name in FIXTURE_PACKAGE_SPECS:
        errors.extend(
            _check_inherited_package_manifest(
                repo_root=repo_root,
                rel_dir=rel_dir,
                label="FixtureConfig",
                expected_pkg_name=pkg_name,
                expected_lib_name=lib_name,
                expected_lib_src=lib_src,
                expected_bin_name=bin_name,
                require_unsafe_forbid=True,
            )
        )

    # Validate isolated ecosystem workspace manifests (edition, MSRV, license, lint inheritance, unsafe forbid).
    eco_manifest_path = repo_root / ECOSYSTEM_MANIFEST
    if eco_manifest_path.is_file():
        try:
            eco_toml = tomllib.loads(eco_manifest_path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            errors.append(f"[Ecosystem] Invalid {ECOSYSTEM_MANIFEST}: {exc}")
        else:
            eco_ws = eco_toml.get("workspace", {})
            if not isinstance(eco_ws, dict):
                errors.append(f"[Ecosystem] {ECOSYSTEM_MANIFEST} missing [workspace]")
            else:
                if str(eco_ws.get("resolver")) != EXPECTED_RESOLVER:
                    errors.append(
                        f"[Ecosystem] {ECOSYSTEM_MANIFEST} expected resolver={EXPECTED_RESOLVER!r}"
                    )
                eco_members = eco_ws.get("members", [])
                if not isinstance(eco_members, list) or not set(REQUIRED_ECOSYSTEM_MEMBERS).issubset(
                    {str(m) for m in eco_members}
                ):
                    errors.append(
                        f"[Ecosystem] {ECOSYSTEM_MANIFEST} must include members {list(REQUIRED_ECOSYSTEM_MEMBERS)}"
                    )
                for eco_member in REQUIRED_ECOSYSTEM_MEMBERS:
                    errors.extend(
                        _check_inherited_package_manifest(
                            repo_root=repo_root,
                            rel_dir=f"ecosystem/{eco_member}",
                            label="Ecosystem",
                            require_unsafe_forbid=True,
                        )
                    )
                for eco_spec in REQUIRED_ECOSYSTEM_TEST_TARGETS:
                    errors.extend(check_required_rust_test_target_manifest(repo_root, eco_spec))

    # rust-toolchain.toml
    toolchain_path = repo_root / "rust-toolchain.toml"
    if not toolchain_path.is_file():
        errors.append("[Toolchain] Missing rust-toolchain.toml")
    else:
        try:
            tc_toml = tomllib.loads(toolchain_path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            errors.append(f"[Toolchain] Invalid rust-toolchain.toml: {exc}")
        else:
            tc = tc_toml.get("toolchain", {})
            if not isinstance(tc, dict):
                errors.append("[Toolchain] Missing [toolchain] section in rust-toolchain.toml")
            else:
                if tc.get("channel") != EXPECTED_DEV_TOOLCHAIN:
                    errors.append(
                        f"[Toolchain] Expected channel = {EXPECTED_DEV_TOOLCHAIN!r}, "
                        f"got {tc.get('channel')!r}"
                    )
                if tc.get("profile") != "minimal":
                    errors.append(
                        f"[Toolchain] Expected profile = 'minimal', got {tc.get('profile')!r}"
                    )
                components = tc.get("components", [])
                if not isinstance(components, list) or not {"rustfmt", "clippy"}.issubset(set(components)):
                    errors.append(
                        f"[Toolchain] rust-toolchain.toml components must include rustfmt and clippy, got {components!r}"
                    )

    # rustfmt.toml
    rustfmt_path = repo_root / "rustfmt.toml"
    if not rustfmt_path.is_file():
        errors.append("[Rustfmt] Missing rustfmt.toml")
    else:
        try:
            fmt_toml = tomllib.loads(rustfmt_path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            errors.append(f"[Rustfmt] Invalid rustfmt.toml: {exc}")
        else:
            if fmt_toml.get("edition") != EXPECTED_EDITION:
                errors.append(
                    f"[Rustfmt] Expected edition = {EXPECTED_EDITION!r}, got {fmt_toml.get('edition')!r}"
                )
            if fmt_toml.get("style_edition") != EXPECTED_EDITION:
                errors.append(
                    f"[Rustfmt] Expected style_edition = {EXPECTED_EDITION!r}, "
                    f"got {fmt_toml.get('style_edition')!r}"
                )
            if fmt_toml.get("unstable_features") is True:
                errors.append("[Rustfmt] Nightly unstable_features must not be enabled")

    return tuple(members), errors


def check_docs_version_and_hygiene(repo_root: Path, manual_version: str | None) -> list[str]:
    """Check version alignment, Apache-2.0 doc sync, version-policy facts, and path hygiene."""

    errors: list[str] = []
    expected_version = manual_version or EXPECTED_MANUAL_VERSION
    if expected_version != EXPECTED_MANUAL_VERSION:
        errors.append(
            f"[Version] Manual version {expected_version!r} differs from expected {EXPECTED_MANUAL_VERSION!r}"
        )

    errors.extend(check_license_file(repo_root))

    for rel in CORE_MARKDOWN_FILES:
        path = repo_root / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if expected_version not in text:
            errors.append(f"[Version] Expected manual version '{expected_version}' missing in {rel}")
        if PERSONAL_PATH_RE.search(text):
            errors.append(f"[Hygiene] Personal absolute machine path detected in {rel}")
        for stale in STALE_LICENSE_PHRASES:
            if stale in text:
                errors.append(
                    f"[License] Stale unconfirmed-license wording {stale!r} still present in {rel}"
                )
        for stale_env in STALE_ENV_PHRASES:
            if stale_env in text:
                errors.append(
                    f"[Hygiene] Machine-specific stale environment note {stale_env!r} found in {rel}"
                )

    for doc_rel in ("README.md", "README_EN.md", "CONTRIBUTING.md"):
        doc_path = repo_root / doc_rel
        if doc_path.is_file():
            doc_text = doc_path.read_text(encoding="utf-8")
            if "Apache License 2.0" not in doc_text or "(./LICENSE)" not in doc_text:
                errors.append(
                    f"[License] {doc_rel} must state Apache License 2.0 and link to ./LICENSE"
                )

    version_policy_path = repo_root / "docs/version-policy.md"
    if version_policy_path.is_file():
        vp_text = version_policy_path.read_text(encoding="utf-8")
        for token in (
            "let chains",
            "1.88.0",
            "str::trim_start_matches",
            "1.30.0",
            "str::strip_prefix",
            "1.45.0",
            "str::trim_prefix",
            "1.100.0",
            "1.85.0",
            "1.100.1",
        ):
            if token not in vp_text:
                errors.append(
                    f"[VersionPolicy] Missing expected reference '{token}' in docs/version-policy.md"
                )

    return errors


def verify_cargo_metadata_alignment(
    metadata: dict[str, object],
    expected_members: tuple[str, ...],
    *,
    repo_root: Path | None = None,
    required_test_targets: tuple[RequiredRustTestTarget, ...] = REQUIRED_RUST_TEST_TARGETS,
    case_insensitive: bool | None = None,
) -> list[str]:
    """Cross-check `cargo metadata --no-deps --format-version 1` output against baseline & required test targets."""

    errors: list[str] = []
    packages = metadata.get("packages")
    if not isinstance(packages, list):
        return ["[Metadata] Invalid cargo metadata JSON: missing 'packages' list"]

    if len(packages) != len(expected_members):
        errors.append(
            f"[Metadata] Expected {len(expected_members)} workspace package(s), got {len(packages)}"
        )

    valid_packages: list[dict[str, object]] = []
    for pkg in packages:
        if not isinstance(pkg, dict):
            continue
        valid_packages.append(pkg)
        name = pkg.get("name")
        if pkg.get("edition") != EXPECTED_EDITION:
            errors.append(
                f"[Metadata] Package {name} edition is {pkg.get('edition')!r}, expected {EXPECTED_EDITION!r}"
            )
        if pkg.get("rust_version") != EXPECTED_MSRV_DECLARATION:
            errors.append(
                f"[Metadata] Package {name} rust_version is {pkg.get('rust_version')!r}, "
                f"expected {EXPECTED_MSRV_DECLARATION!r}"
            )
        if pkg.get("license") != EXPECTED_LICENSE:
            errors.append(
                f"[Metadata] Package {name} license is {pkg.get('license')!r}, "
                f"expected {EXPECTED_LICENSE!r}"
            )
        publish = pkg.get("publish")
        if publish != []:
            errors.append(
                f"[Metadata] Package {name} must disable publishing (publish = []), got {publish!r}"
            )

    for member in expected_members:
        expected_member_manifest: str | Path = (
            (repo_root / member / "Cargo.toml") if repo_root is not None else f"{member}/Cargo.toml"
        )
        member_found = any(
            isinstance(pkg.get("manifest_path"), str)
            and bool(pkg.get("manifest_path"))
            and paths_equal(
                str(pkg["manifest_path"]),
                expected_member_manifest,
                workspace_root=repo_root,
                case_insensitive=case_insensitive,
            )
            for pkg in valid_packages
        )
        if not member_found:
            errors.append(
                f"[Metadata] Expected workspace member {member!r} (manifest {expected_member_manifest}) "
                "not found in cargo metadata packages"
            )

    # Verify every required Rust integration test target exists on the exact package,
    # manifest_path, target name, kind='test', src_path, test=true, and without gating features.
    for spec in required_test_targets:
        expected_manifest: str | Path = (
            (repo_root / spec.member_dir / "Cargo.toml")
            if repo_root is not None
            else f"{spec.member_dir}/Cargo.toml"
        )
        expected_src: str | Path = (
            (repo_root / spec.rel_src_path)
            if repo_root is not None
            else spec.rel_src_path
        )

        matched_pkg: dict[str, object] | None = None
        for pkg in valid_packages:
            if pkg.get("name") != spec.package:
                continue
            raw_manifest = pkg.get("manifest_path")
            if not isinstance(raw_manifest, str) or not raw_manifest:
                continue
            if paths_equal(
                raw_manifest,
                expected_manifest,
                workspace_root=repo_root,
                case_insensitive=case_insensitive,
            ):
                matched_pkg = pkg
                break

        if matched_pkg is None:
            errors.append(
                f"[Metadata] Missing workspace package {spec.package!r} at manifest {expected_manifest} "
                f"for required test target {spec.target_name!r}"
            )
            continue

        targets = matched_pkg.get("targets")
        if not isinstance(targets, list):
            errors.append(
                f"[Metadata] Package {spec.package!r} missing 'targets' list in cargo metadata"
            )
            continue

        same_name_targets = [
            t for t in targets if isinstance(t, dict) and t.get("name") == spec.target_name
        ]
        if not same_name_targets:
            errors.append(
                f"[Metadata] Package {spec.package!r} missing required integration test target "
                f"{spec.target_name!r} (expected kind='test', src={spec.rel_src_path})"
            )
            continue

        exact_match = False
        mismatch_reasons: list[str] = []
        for target in same_name_targets:
            kinds = target.get("kind")
            src_path = target.get("src_path")
            is_test_enabled = target.get("test")
            req_features = target.get("required-features")

            target_issues: list[str] = []
            if not isinstance(kinds, list) or "test" not in kinds:
                target_issues.append(f"kind={kinds!r} (expected 'test')")
            if not isinstance(src_path, str) or not paths_equal(
                src_path,
                expected_src,
                workspace_root=repo_root,
                case_insensitive=case_insensitive,
            ):
                target_issues.append(f"src_path={src_path!r} (expected {expected_src})")
            if is_test_enabled is not True:
                target_issues.append(f"test={is_test_enabled!r} (expected True)")
            if req_features:
                target_issues.append(f"required-features={req_features!r} (must be empty)")

            if not target_issues:
                exact_match = True
                break
            mismatch_reasons.append("; ".join(target_issues))

        if not exact_match:
            errors.append(
                f"[Metadata] Package {spec.package!r} target {spec.target_name!r} failed identity check: "
                + " | ".join(mismatch_reasons)
            )

    return errors



def check_rule_references(text: str, ids: set[str], filename: str) -> list[str]:
    refs = set(re.findall(r"(?<![A-Za-z0-9_])RS-[A-Z]+-\d{3}(?![A-Za-z0-9_])", text))
    return [f"[Links] {filename} references unknown {rid}" for rid in sorted(refs - ids)]


def check_skill(skill_root: Path, rules) -> tuple[int, list[str]]:
    """Resolve local paths strictly within the distributable directory, including on detached copies."""
    from .generator import PART_SLICE_SPECS
    from .manual import verify_markdown_links

    filenames = ["SKILL.md", *sorted(p.relative_to(skill_root).as_posix()
                                     for p in (skill_root / "references").glob("*.md"))]
    checked, errors = verify_markdown_links(skill_root, filenames)
    paths = {part: name for part, name, _ in PART_SLICE_SPECS}
    expected = {r.rule_id: paths.get(r.part) for r in rules}
    anchors, index = [], []
    for filename in filenames:
        path = skill_root / filename
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        errors.extend(check_rule_references(text, set(expected), filename))
        if re.search(r"(?i)(?:[a-z]:[\\/]+users[\\/]|/(?:home|Users)/|modern-java-guidelines)", text):
            errors.append(f"[Skill] Non-portable reference in {filename}")
        if path.name == "00-rule-index.md":
            index = re.findall(r"\[`(RS-[A-Z]+-\d{3})`\]\(\./([^#]+)#([\w-]+)\)", text)
        elif filename != "SKILL.md":
            ids = re.findall(r'<a id="(rs-[a-z]+-\d{3})"></a>', text)
            if ids != [rid.lower() for rid in re.findall(r'^### (RS-[A-Z]+-\d{3})：', text, re.M)]:
                errors.append(f"[Skill] Heading/anchor mismatch in {filename}")
            anchors.extend((rid.upper(), path.name, rid) for rid in ids)
            if text.count('#### 参考资料') != len(ids) or 'https://' not in text:
                errors.append(f"[Skill] Missing technical sources in {filename}")
    want = sorted((rid, filename, rid.lower()) for rid, filename in expected.items())
    if sorted(index) != want or sorted(anchors) != want:
        errors.append("[Skill] Missing, duplicate or misdirected ID in index or slices")
    return checked, errors
