"""Single-source-of-truth parser and strict validator for the Chinese Rust manual."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
import re
import shlex
import unicodedata
from urllib.parse import unquote

from . import (
    ALLOCATED_IDS,
    RETIRED_RULE_IDS,
    CORE_VERIFY_PHASE_FLAGS,
    DIAGNOSTIC_CAPABILITY_FIXTURES,
    ECOSYSTEM_MANIFEST,
    EXPECTED_DEV_TOOLCHAIN,
    EXPECTED_EDITION,
    EXPECTED_MSRV_DECLARATION,
    EXPECTED_MSRV_TOOLCHAIN,
    EXPECTED_RULE_LEVELS,
    KNOWN_BIN_PACKAGES,
    KNOWN_ECOSYSTEM_INTEGRATION_TESTS,
    KNOWN_ECOSYSTEM_PACKAGES,
    KNOWN_INTEGRATION_TESTS,
    KNOWN_WORKSPACE_PACKAGES,
    MANUAL_FILENAME,
    REQUIRED_ECOSYSTEM_TEST_TARGETS,
    REQUIRED_RULE_CAPABILITIES,
    REQUIRED_RULE_IDS,
    REQUIRED_RUST_TEST_TARGETS,
    doctest_capability,
    scheduled_required_rust_test_runs,
    unit_test_capability,
    validate_verify_cli_flags,
)
from .repo_checks import check_required_rust_test_target_manifest

VALID_LEVELS = frozenset({"【强制】", "【推荐】", "【参考】"})
VALID_SCENES = frozenset({"APP", "LIB", "INFRA", "TEST", "EXAMPLE"})
VALID_EVIDENCE = frozenset(
    {
        "LANG",
        "STD",
        "TOOL",
        "IMPL",
        "UNSTABLE",
        "RFC",
        "OFFICIAL",
        "ECOSYSTEM",
        "INDUSTRY",
        "LINGXIAO",
    }
)
VALID_VERIFICATION_METHODS = frozenset(
    {
        "编译诊断",
        "静态检查",
        "运行期测试",
        "文档测试",
        "性能基准",
        "人工评审",
    }
)
AUTOMATED_VERIFICATION_METHODS = VALID_VERIFICATION_METHODS - {"人工评审"}

VALID_EDITIONS = frozenset({"2015", "2018", "2021", "2024"})
ALLOWED_CARGO_TOOLCHAINS = frozenset({f"+{EXPECTED_DEV_TOOLCHAIN}", f"+{EXPECTED_MSRV_TOOLCHAIN}"})
ALLOWED_CARGO_SUBCOMMANDS = frozenset({"fmt", "check", "clippy", "test", "doc", "metadata", "run"})
UNINTEGRATED_TOOL_TOKENS = frozenset({"miri", "nextest", "criterion", "bench", "+nightly"})
SHELL_META_RE = re.compile(r"[;&|`$><\n\r]")

# Base capabilities actually executed by `scripts/verify.py --workspace`
# (integration test capabilities are derived strictly from `scheduled_required_rust_test_runs()`
# so the unified runner NEVER claims release capabilities for targets with `verify_release=False`).
BASE_WORKSPACE_CAPABILITIES: frozenset[str] = frozenset(
    {
        "format_check",
        "compile_check",
        "workspace_clippy",
        "rust_doc_build",
        "metadata_check",
        "cli_smoke_run",
    }
    | {unit_test_capability(pkg) for pkg in KNOWN_WORKSPACE_PACKAGES}
    | {doctest_capability(pkg) for pkg in KNOWN_WORKSPACE_PACKAGES}
)

COMPILE_DIAGNOSTIC_CAPABILITIES: frozenset[str] = frozenset(
    {
        "ownership_move_diagnostics",
        "ownership_borrow_conflict_diagnostics",
        "ownership_local_ref_diagnostics",
        "ownership_lifetime_diagnostics",
    }
)
STATIC_CHECK_CAPABILITIES: frozenset[str] = frozenset(
    {
        "format_check",
        "workspace_clippy",
        "clippy_diagnostics",
        "lint_inheritance",
        "metadata_check",
        "ecosystem_format_check",
        "ecosystem_clippy",
        "configs_template_checks",
    }
)


def _doctest_capabilities() -> frozenset[str]:
    caps: set[str] = set()
    for pkg in KNOWN_WORKSPACE_PACKAGES:
        for rel in (False, True):
            for msrv in (False, True):
                caps.add(doctest_capability(pkg, release_mode=rel, msrv=msrv, ecosystem=False))
    for pkg in KNOWN_ECOSYSTEM_PACKAGES:
        for rel in (False, True):
            for msrv in (False, True):
                caps.add(doctest_capability(pkg, release_mode=rel, msrv=msrv, ecosystem=True))
    return frozenset(caps)


DOCTEST_CAPABILITIES: frozenset[str] = _doctest_capabilities()
BENCHMARK_CAPABILITIES: frozenset[str] = frozenset()  # No benchmark runner integrated yet.


def _runtime_test_capabilities() -> frozenset[str]:
    caps: set[str] = {
        "cli_smoke_run",
        "semantic_counterexample",
        "verifier_self_tests",
        "msrv_compat",
        "msrv_tests",
        "msrv_release_tests",
        "ecosystem_msrv_tests",
        "ecosystem_msrv_release_tests",
    }
    for pkg in KNOWN_WORKSPACE_PACKAGES:
        for rel in (False, True):
            for msrv in (False, True):
                caps.add(unit_test_capability(pkg, release_mode=rel, msrv=msrv, ecosystem=False))
    for pkg in KNOWN_ECOSYSTEM_PACKAGES:
        for rel in (False, True):
            for msrv in (False, True):
                caps.add(unit_test_capability(pkg, release_mode=rel, msrv=msrv, ecosystem=True))
    for spec in REQUIRED_RUST_TEST_TARGETS + REQUIRED_ECOSYSTEM_TEST_TARGETS:
        caps.add(spec.capability)
        caps.add(spec.capability_for_profile(release_mode=True))
        caps.add(f"msrv_{spec.capability}")
        caps.add(f"msrv_{spec.capability_for_profile(release_mode=True)}")
    return frozenset(caps)


def _method_backing_capabilities(method: str) -> frozenset[str]:
    if method == "编译诊断":
        return COMPILE_DIAGNOSTIC_CAPABILITIES
    if method == "静态检查":
        return STATIC_CHECK_CAPABILITIES
    if method == "运行期测试":
        return _runtime_test_capabilities()
    if method == "文档测试":
        return DOCTEST_CAPABILITIES
    if method == "性能基准":
        return BENCHMARK_CAPABILITIES
    return frozenset()


def _active_diagnostic_capabilities(repo_root: Path | None) -> frozenset[str]:
    caps: set[str] = {"lint_inheritance"}
    for cap, fixture_dirs in DIAGNOSTIC_CAPABILITY_FIXTURES.items():
        if repo_root is None or all(
            (repo_root / fdir / "Cargo.toml").is_file() and (repo_root / fdir / "src/lib.rs").is_file()
            for fdir in fixture_dirs
        ):
            caps.add(cap)
    return frozenset(caps)


def _scheduled_workspace_rust_test_capabilities(repo_root: Path | None) -> frozenset[str]:
    """Capabilities actually executed by `runner.run_required_rust_test_targets` (P3-FIX-01).

    Only targets with `verify_release=True` gain a release capability from `--workspace`.
    """

    caps: set[str] = set()
    for spec, release_mode in scheduled_required_rust_test_runs():
        if repo_root is None or not check_required_rust_test_target_manifest(repo_root, spec):
            caps.add(spec.capability_for_profile(release_mode=release_mode))
    return frozenset(caps)


def _cargo_rust_test_capabilities(
    repo_root: Path | None,
    *,
    package_name: str | None = None,
    release_mode: bool = False,
    ecosystem: bool = False,
) -> frozenset[str]:
    """Capabilities granted by a direct `cargo test` command for a single profile (debug OR release)."""

    targets = REQUIRED_ECOSYSTEM_TEST_TARGETS if ecosystem else REQUIRED_RUST_TEST_TARGETS
    caps: set[str] = set()
    for spec in targets:
        if package_name is not None and spec.package != package_name:
            continue
        if repo_root is None or not check_required_rust_test_target_manifest(repo_root, spec):
            caps.add(spec.capability_for_profile(release_mode=release_mode))
    return frozenset(caps)


def _ecosystem_phase_capabilities(repo_root: Path | None) -> frozenset[str]:
    if repo_root is not None and not (repo_root / ECOSYSTEM_MANIFEST).is_file():
        return frozenset()
    caps: set[str] = {
        "ecosystem_format_check",
        "ecosystem_clippy",
        "ecosystem_msrv_tests",
    }
    for pkg in KNOWN_ECOSYSTEM_PACKAGES:
        caps.add(unit_test_capability(pkg, ecosystem=True))
        caps.add(unit_test_capability(pkg, ecosystem=True, msrv=True))
        caps.add(doctest_capability(pkg, ecosystem=True))
        caps.add(doctest_capability(pkg, msrv=True, ecosystem=True))
    integrations = _cargo_rust_test_capabilities(repo_root, release_mode=False, ecosystem=True)
    caps.update(integrations)
    caps.update(f"msrv_{cap}" for cap in integrations)
    caps.update({"ecosystem_check", "ecosystem_doc_build", "ecosystem_msrv_check"})
    return frozenset(caps)


def _phase_capabilities(flag: str, repo_root: Path | None) -> frozenset[str]:
    if flag == "--rules":
        return frozenset({"rules_schema", "lint_inheritance", "generated_artifacts_sync"})
    if flag == "--generated":
        return frozenset({"generated_artifacts_sync"})
    if flag == "--configs":
        return frozenset({"configs_template_checks"})
    if flag == "--workspace":
        return BASE_WORKSPACE_CAPABILITIES | _scheduled_workspace_rust_test_capabilities(repo_root)
    if flag == "--diagnostics":
        return _active_diagnostic_capabilities(repo_root)
    if flag == "--self-tests":
        return frozenset({"verifier_self_tests"})
    if flag == "--msrv":
        return frozenset(
            {"msrv_compat", "msrv_compile_check", "msrv_tests"}
            | {f"msrv_{c}" for c in _scheduled_workspace_rust_test_capabilities(repo_root)}
            | {unit_test_capability(p, msrv=True) for p in KNOWN_WORKSPACE_PACKAGES}
            | {doctest_capability(p, msrv=True) for p in KNOWN_WORKSPACE_PACKAGES}
        )
    if flag == "--ecosystem":
        return _ecosystem_phase_capabilities(repo_root)
    if flag == "--site":
        return frozenset({"site_build_and_search"})
    return frozenset()


def _all_verify_capabilities(repo_root: Path | None) -> frozenset[str]:
    caps: set[str] = set()
    for fl in CORE_VERIFY_PHASE_FLAGS:
        caps.update(_phase_capabilities(fl, repo_root))
    return frozenset(caps)


ALLOWED_META_KEYS = frozenset(
    {
        "规则 ID",
        "约束等级",
        "适用场景",
        "版本作用域",
        "规则依据",
        "验证方式",
        "验证入口",
        "自动化覆盖",
        "人工检查要求",
        "自动化边界",
    }
)
ALWAYS_REQUIRED_META_KEYS = (
    "规则 ID",
    "约束等级",
    "适用场景",
    "版本作用域",
    "规则依据",
    "验证方式",
    "自动化边界",
)

MANUAL_REVIEW_REQUIRED_MARKERS = ("检查对象：", "判定条件：", "提交证据：")
MANUAL_REVIEW_MIN_LENGTH = 30
APPENDIX_START_MARKER = "<!-- GENERATED:RULE_MAPPING_TABLE:START -->"
APPENDIX_END_MARKER = "<!-- GENERATED:RULE_MAPPING_TABLE:END -->"

PLACEHOLDER_TEXT_RE = re.compile(
    r"(?:\b(?:TODO|TBD|FIXME|XXX|PLACEHOLDER)\b|待补充|待完善|待填写|待实现|待定|占位符|占位内容|占位文本)",
    re.IGNORECASE,
)
INLINE_CODE_SPAN_RE = re.compile(r"`[^`]*`")
FAKE_PURE_MANUAL_CLAIM_RE = re.compile(
    r"(?:无需人工|不需要人工|全自动门禁|全自动覆盖|已全自动)"
)
FAKE_UNINTEGRATED_TOOL_CLAIM_RE = re.compile(
    r"(?:已接入|已通过|已运行|已启用)(?:[^，。；;\n]{0,16})?(?:Miri|Criterion|cargo-nextest|nextest|性能基准|Nightly)",
    re.IGNORECASE,
)

REQUIRED_SECTIONS = (
    "要求",
    "理由",
    "正例",
    "反例",
    "例外与边界",
    "参考资料",
)

FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
RULE_HEADING_RE = re.compile(r"^(RS-[A-Z]{2,6}-\d{3})：(.+?)\s*$")
META_LINE_RE = re.compile(r"^-\s+\*\*([^*]+)\*\*：(.+?)\s*$")
VERSION_LINE_RE = re.compile(r"^-\s+\*\*手册版本\*\*：`([^`]+)`")
SINGLE_BACKTICK_RE = re.compile(r"^`([^`]+)`$")
RULE_ID_RE = re.compile(r"^RS-[A-Z]{2,6}-\d{3}$")
EDITION_PART_RE = re.compile(r"^Edition\s+(\d{4})$")
SEMVER_PART_RE = re.compile(r"^(MSRV|Toolchain)\s+(\d+)\.(\d+)\.(\d+)$")
EXTRA_SCOPE_PART_RE = re.compile(r"^(?:MinFeature|Feature|Target|Env)\s+\S+.*$")
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
LINK_RE = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\((<[^>]+>|[^)\s]+)(?:\s+\"[^\"]*\")?\)")
PART_HEADING_RE = re.compile(r"^第[一二三四五六七八九十]+篇\s+.+$")
CHAPTER_HEADING_RE = re.compile(r"^第\d+章\s+.+$")
MAPPING_SECTION_HEADINGS = (
    "## 附录：可执行规则字典与自动化门禁映射",
    "## 五、已接入的验证方式与真实覆盖边界",
)
COMMAND_LIKE_IN_MANUAL_RE = re.compile(
    r"`[^`]*\b(?:cargo|python|rustc|cargo-nextest|nextest|miri|criterion)\b[^`]*`"
    r"|\b(?:cargo|python|rustc)\s+\S+"
    r"|\b(?:cargo-nextest|cargo-miri)\b"
    r"|scripts/verify\.py"
)


@dataclass(frozen=True)
class VersionScope:
    edition: str
    msrv: str
    toolchain: str
    extras: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "edition": self.edition,
            "msrv": self.msrv,
            "toolchain": self.toolchain,
            "extras": list(self.extras),
        }


@dataclass(frozen=True)
class RuleRecord:
    """Structured representation extracted directly from the manual Markdown."""

    rule_id: str
    title: str
    level: str
    part: str
    chapter: str
    scenes: tuple[str, ...]
    version_scope: str
    version_scope_parsed: VersionScope | None
    evidence: tuple[str, ...]
    verification_methods: tuple[str, ...]
    verification_entries: tuple[str, ...]
    automation_coverage: str
    manual_review_requirements: str
    verification_capabilities: tuple[str, ...]
    automation_boundary: str
    line_number: int
    sections: dict[str, str]
    command_capabilities: tuple[str, ...] = ()

    @property
    def is_manual_only(self) -> bool:
        return self.verification_methods == ("人工评审",)

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.rule_id,
            "title": self.title,
            "level": self.level,
            "part": self.part,
            "chapter": self.chapter,
            "scenes": list(self.scenes),
            "version_scope": self.version_scope,
            "version_scope_parsed": (
                self.version_scope_parsed.to_dict() if self.version_scope_parsed else None
            ),
            "evidence": list(self.evidence),
            "verification_methods": list(self.verification_methods),
            "is_manual_only": self.is_manual_only,
            "verification_entries": list(self.verification_entries),
            "automation_coverage": self.automation_coverage,
            "manual_review_requirements": self.manual_review_requirements,
            "verification_capabilities": list(self.verification_capabilities),
            "command_capabilities": list(self.command_capabilities),
            "automation_boundary": self.automation_boundary,
            "line_number": self.line_number,
        }


@dataclass(frozen=True)
class ManualParseResult:
    """Result of parsing and validating the authoritative Chinese manual."""

    version: str | None
    rules: tuple[RuleRecord, ...]
    errors: tuple[str, ...]


def _update_fence(line: str, current_fence: str | None) -> tuple[str | None, bool]:
    match = FENCE_RE.match(line)
    if not match:
        return current_fence, False
    marker = match.group(1)
    if current_fence is None:
        return marker, True
    if (
        marker[0] == current_fence[0]
        and len(marker) >= len(current_fence)
        and line.strip() == marker
    ):
        return None, True
    return current_fence, False


def _parse_strict_backtick_list(raw: str, sep: str, field_name: str) -> tuple[list[str], list[str]]:
    """Parse an entire field strictly as `sep`-separated backtick-wrapped tokens."""

    stripped = raw.strip()
    if not stripped:
        return [], [f"{field_name} is empty"]

    parts = stripped.split(sep)
    tokens: list[str] = []
    errors: list[str] = []
    for part in parts:
        item = part.strip()
        match = SINGLE_BACKTICK_RE.match(item)
        if not match or not match.group(1).strip():
            errors.append(
                f"{field_name} contains unquoted or malformed segment {item!r} "
                f"(every item must be backtick-wrapped and separated by {sep!r})"
            )
            continue
        tokens.append(match.group(1).strip())
    return tokens, errors


def _validate_honest_text(
    raw: str,
    context: str,
    *,
    is_manual_only: bool = False,
) -> list[str]:
    """Reject placeholder stubs and false claims about unintegrated tools or fake automation."""

    errors: list[str] = []
    prose_only = INLINE_CODE_SPAN_RE.sub(" ", raw)
    m_placeholder = PLACEHOLDER_TEXT_RE.search(prose_only)
    if m_placeholder:
        errors.append(
            f"{context} contains placeholder/TODO marker {m_placeholder.group(0)!r}"
        )
    m_unintegrated = FAKE_UNINTEGRATED_TOOL_CLAIM_RE.search(raw)
    if m_unintegrated:
        errors.append(
            f"{context} falsely claims unintegrated tool/gate {m_unintegrated.group(0)!r}"
        )
    if is_manual_only:
        m_fake_auto = FAKE_PURE_MANUAL_CLAIM_RE.search(raw)
        if m_fake_auto:
            errors.append(
                f"{context} is pure 人工评审 and must not claim {m_fake_auto.group(0)!r}"
            )
    return errors


def _validate_manual_review_text(raw: str, context: str) -> list[str]:
    """Ensure pure manual-review rules define concrete target, criterion, and required evidence."""

    errors: list[str] = []
    stripped = raw.strip()
    errors.extend(_validate_honest_text(stripped, context, is_manual_only=True))
    if len(stripped) < MANUAL_REVIEW_MIN_LENGTH:
        errors.append(
            f"{context} manual review requirements are too short ({len(stripped)} chars); "
            f"must specify concrete inspection target, pass/fail criterion, and required evidence"
        )
    missing = [m for m in MANUAL_REVIEW_REQUIRED_MARKERS if m not in stripped]
    if missing:
        errors.append(
            f"{context} manual review requirements missing required section(s): {', '.join(missing)}"
        )
    else:
        for idx, marker in enumerate(MANUAL_REVIEW_REQUIRED_MARKERS):
            start = stripped.index(marker) + len(marker)
            end = (
                stripped.index(MANUAL_REVIEW_REQUIRED_MARKERS[idx + 1])
                if idx + 1 < len(MANUAL_REVIEW_REQUIRED_MARKERS)
                else len(stripped)
            )
            segment = stripped[start:end].strip(" ；;。.")
            if len(segment) < 4:
                errors.append(
                    f"{context} manual review section '{marker}' must provide substantive criteria"
                )
    return errors


def extract_manual_inspection_focus(manual_review_requirements: str) -> str:
    """Derive the deterministic Appendix inspection-focus summary from SSOT manual review requirements."""

    text = manual_review_requirements.strip()
    if "检查对象：" in text:
        start = text.index("检查对象：") + len("检查对象：")
        end = text.index("判定条件：") if "判定条件：" in text[start:] else len(text)
        focus = text[start:end].strip(" ；;。.")
    else:
        focus = text.strip(" ；;。.")
    if focus and not focus.startswith(("审查", "检查", "核对")):
        focus = f"审查{focus}"
    return focus


def _escape_md_cell(text: str) -> str:
    return text.replace("|", "\\|").strip()


def render_appendix_mapping_table(rules: Sequence[RuleRecord]) -> str:
    """Deterministically render the Appendix gate mapping table strictly from formal rule SSOT."""

    rows = [
        "| 规则 ID | 约束等级 | 验证方式 | 已接入的实际验证入口 / 人工检查焦点 | 自动化真实覆盖范围 | 必须由人工评审或补充测试把关的边界 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for rule in rules:
        methods_cell = "、".join(f"`{m}`" for m in rule.verification_methods)
        if rule.is_manual_only:
            entry_cell = _escape_md_cell(
                extract_manual_inspection_focus(rule.manual_review_requirements)
            )
            auto_cell = "无自动化门禁（纯人工评审）"
        else:
            entry_cell = "、".join(f"`{e}`" for e in rule.verification_entries)
            auto_cell = _escape_md_cell(rule.automation_coverage or "已接入上述验证入口")
        boundary_cell = _escape_md_cell(rule.automation_boundary)
        rows.append(
            f"| `{rule.rule_id}` | {rule.level} | {methods_cell} | {entry_cell} | {auto_cell} | {boundary_cell} |"
        )
    return "\n".join(rows)


def _parse_version_scope(
    raw: str,
    *,
    rule_id: str,
    check_baseline_contracts: bool,
) -> tuple[VersionScope | None, list[str]]:
    """Parse structured `Edition <year>` / `MSRV <x.y.z>` / `Toolchain <x.y.z>` version scope."""

    errors: list[str] = []
    stripped = raw.strip()
    if not stripped:
        return None, ["version scope is empty"]

    parts = [p.strip() for p in stripped.split("/")]
    if len(parts) < 3:
        return None, [
            f"version scope {raw!r} must contain at least 3 '/' separated backtick segments: "
            "`Edition <year>` / `MSRV <x.y.z>` / `Toolchain <x.y.z>`"
        ]

    unwrapped: list[str] = []
    for seg in parts:
        m = SINGLE_BACKTICK_RE.match(seg)
        if not m or not m.group(1).strip():
            errors.append(
                f"version scope segment {seg!r} must be strictly backtick-wrapped"
            )
            continue
        unwrapped.append(m.group(1).strip())

    if errors or len(unwrapped) < 3:
        return None, errors

    ed_match = EDITION_PART_RE.match(unwrapped[0])
    if not ed_match:
        errors.append(f"invalid Edition segment {unwrapped[0]!r} (expected 'Edition <YYYY>')")
        edition = ""
    else:
        edition = ed_match.group(1)
        if edition not in VALID_EDITIONS:
            errors.append(f"unsupported Rust Edition {edition!r} (valid: {sorted(VALID_EDITIONS)})")

    msrv_match = SEMVER_PART_RE.match(unwrapped[1])
    if not msrv_match or msrv_match.group(1) != "MSRV":
        errors.append(f"invalid MSRV segment {unwrapped[1]!r} (expected 'MSRV <major.minor.patch>')")
        msrv = ""
        msrv_major_minor = ""
    else:
        msrv = f"{msrv_match.group(2)}.{msrv_match.group(3)}.{msrv_match.group(4)}"
        msrv_major_minor = f"{msrv_match.group(2)}.{msrv_match.group(3)}"

    tc_match = SEMVER_PART_RE.match(unwrapped[2])
    if not tc_match or tc_match.group(1) != "Toolchain":
        errors.append(
            f"invalid Toolchain segment {unwrapped[2]!r} (expected 'Toolchain <major.minor.patch>')"
        )
        toolchain = ""
    else:
        toolchain = f"{tc_match.group(2)}.{tc_match.group(3)}.{tc_match.group(4)}"

    extras: list[str] = []
    for extra in unwrapped[3:]:
        if not EXTRA_SCOPE_PART_RE.match(extra):
            errors.append(
                f"unrecognized extra version scope qualifier {extra!r} "
                "(expected MinFeature/Feature/Target/Env qualifier)"
            )
        else:
            extras.append(extra)

    if not errors and check_baseline_contracts:
        if edition != EXPECTED_EDITION:
            errors.append(
                f"Edition {edition!r} conflicts with engineering baseline {EXPECTED_EDITION!r}"
            )
        if msrv != EXPECTED_MSRV_TOOLCHAIN or msrv_major_minor != EXPECTED_MSRV_DECLARATION:
            errors.append(
                f"MSRV {msrv!r} conflicts with engineering baseline "
                f"{EXPECTED_MSRV_TOOLCHAIN!r} (Cargo rust-version {EXPECTED_MSRV_DECLARATION!r})"
            )
        if toolchain != EXPECTED_DEV_TOOLCHAIN:
            errors.append(
                f"Toolchain {toolchain!r} conflicts with fixed toolchain {EXPECTED_DEV_TOOLCHAIN!r}"
            )

    if errors:
        return None, errors
    return VersionScope(edition=edition, msrv=msrv, toolchain=toolchain, extras=tuple(extras)), []


def _parse_cargo_scope_and_flags(
    *,
    subcmd: str,
    cargo_args: list[str],
    entry: str,
    allow_workspace: bool,
    allowed_bool_flags: frozenset[str],
    target_bool_flags: frozenset[str] = frozenset(),
    allow_test_name_flag: bool = False,
    allow_format_version_flag: bool = False,
    allow_manifest_path_flag: bool = False,
    repo_root: Path | None = None,
) -> tuple[dict[str, object], list[str]]:
    """Parse structured Cargo subcommand options strictly without shell execution."""

    errors: list[str] = []
    seen_flags: set[str] = set()
    scope_workspace = False
    package_name: str | None = None
    manifest_path: str | None = None
    target_selectors: list[str] = []
    test_target_name: str | None = None
    format_version: str | None = None

    # Pre-scan `--manifest-path` so package/target validation uses the exact workspace registry
    # regardless of argument order.
    scan_idx = 0
    while scan_idx < len(cargo_args):
        if cargo_args[scan_idx] == "--manifest-path":
            if not allow_manifest_path_flag:
                errors.append(f"'--manifest-path' is not supported for cargo {subcmd} in {entry!r}")
                scan_idx += 1
                continue
            if manifest_path is not None:
                errors.append(f"duplicate '--manifest-path' flag in {entry!r}")
                scan_idx += 2
                continue
            if scan_idx + 1 >= len(cargo_args) or cargo_args[scan_idx + 1].startswith("-"):
                errors.append(f"missing path after '--manifest-path' in {entry!r}")
                scan_idx += 1
                continue
            raw_mp = cargo_args[scan_idx + 1].replace("\\", "/")
            if raw_mp != ECOSYSTEM_MANIFEST:
                errors.append(
                    f"unsupported '--manifest-path' {raw_mp!r} in {entry!r} "
                    f"(only {ECOSYSTEM_MANIFEST!r} is registered)"
                )
            else:
                manifest_path = raw_mp
                if repo_root is not None and not (repo_root / ECOSYSTEM_MANIFEST).is_file():
                    errors.append(f"missing ecosystem manifest {ECOSYSTEM_MANIFEST!r} for {entry!r}")
            scan_idx += 2
            continue
        scan_idx += 1

    is_ecosystem = manifest_path == ECOSYSTEM_MANIFEST
    known_packages = KNOWN_ECOSYSTEM_PACKAGES if is_ecosystem else KNOWN_WORKSPACE_PACKAGES
    known_tests_map = (
        KNOWN_ECOSYSTEM_INTEGRATION_TESTS if is_ecosystem else KNOWN_INTEGRATION_TESTS
    )
    target_specs = REQUIRED_ECOSYSTEM_TEST_TARGETS if is_ecosystem else REQUIRED_RUST_TEST_TARGETS

    idx = 0
    while idx < len(cargo_args):
        tok = cargo_args[idx]
        if tok == "--manifest-path":
            idx += 2 if (idx + 1 < len(cargo_args) and not cargo_args[idx + 1].startswith("-")) else 1
            continue

        if tok == "--workspace":
            if not allow_workspace:
                errors.append(f"'--workspace' is not supported for cargo {subcmd} in {entry!r}")
            elif scope_workspace:
                errors.append(f"duplicate '--workspace' flag in {entry!r}")
            else:
                scope_workspace = True
            idx += 1
            continue

        if tok in ("-p", "--package"):
            if package_name is not None:
                errors.append(f"duplicate package flag '{tok}' in {entry!r}")
            if idx + 1 >= len(cargo_args) or cargo_args[idx + 1].startswith("-"):
                errors.append(f"missing package name after '{tok}' in {entry!r}")
                idx += 1
                continue
            pkg_val = cargo_args[idx + 1]
            if pkg_val not in known_packages:
                errors.append(
                    f"unknown workspace package {pkg_val!r} in {entry!r} "
                    f"(expected one of {sorted(known_packages)})"
                )
            else:
                package_name = pkg_val
            idx += 2
            continue

        if allow_test_name_flag and tok == "--test":
            if test_target_name is not None:
                errors.append(f"duplicate '--test' flag in {entry!r}")
            if idx + 1 >= len(cargo_args) or cargo_args[idx + 1].startswith("-"):
                errors.append(f"missing integration test target name after '--test' in {entry!r}")
                idx += 1
                continue
            t_val = cargo_args[idx + 1]
            test_target_name = t_val
            target_selectors.append(f"--test:{t_val}")
            idx += 2
            continue

        if allow_format_version_flag and tok == "--format-version":
            if format_version is not None:
                errors.append(f"duplicate '--format-version' flag in {entry!r}")
            if idx + 1 >= len(cargo_args) or cargo_args[idx + 1].startswith("-"):
                errors.append(f"missing value after '--format-version' in {entry!r}")
                idx += 1
                continue
            fv = cargo_args[idx + 1]
            if fv != "1":
                errors.append(f"unsupported cargo metadata --format-version {fv!r} in {entry!r}")
            else:
                format_version = fv
            idx += 2
            continue

        if tok in target_bool_flags:
            if tok in seen_flags:
                errors.append(f"duplicate flag '{tok}' in {entry!r}")
            else:
                seen_flags.add(tok)
                target_selectors.append(tok)
            idx += 1
            continue

        if tok in allowed_bool_flags:
            if tok in seen_flags:
                errors.append(f"duplicate flag '{tok}' in {entry!r}")
            else:
                seen_flags.add(tok)
            idx += 1
            continue

        errors.append(f"unknown or unsupported cargo {subcmd} argument {tok!r} in {entry!r}")
        idx += 1

    if scope_workspace and package_name is not None:
        errors.append(f"cargo {subcmd} cannot combine '--workspace' with '-p/--package' in {entry!r}")

    if len(target_selectors) > 1:
        errors.append(
            f"cargo {subcmd} cannot combine multiple target selectors {target_selectors} in {entry!r}"
        )

    if test_target_name is not None:
        if package_name is None:
            errors.append(
                f"cargo {subcmd} with '--test' must specify '-p <pkg>' in a multi-package workspace in {entry!r}"
            )
        else:
            known_tests = known_tests_map.get(package_name, frozenset())
            if test_target_name not in known_tests:
                errors.append(
                    f"unknown integration test target {test_target_name!r} for package {package_name!r} "
                    f"in {entry!r} (expected one of {sorted(known_tests)})"
                )
            elif repo_root is not None:
                matched_specs = [
                    spec
                    for spec in target_specs
                    if spec.package == package_name and spec.target_name == test_target_name
                ]
                for spec in matched_specs:
                    for manifest_err in check_required_rust_test_target_manifest(repo_root, spec):
                        errors.append(f"invalid target configuration for {entry!r}: {manifest_err}")

    return (
        {
            "workspace": scope_workspace,
            "package": package_name,
            "manifest_path": manifest_path,
            "ecosystem": is_ecosystem,
            "flags": seen_flags,
            "target_selector": target_selectors[0] if len(target_selectors) == 1 else None,
            "test_target": test_target_name,
            "format_version": format_version,
        },
        errors,
    )


def _validate_cargo_command(
    tokens: list[str],
    entry: str,
    repo_root: Path | None,
) -> tuple[frozenset[str], list[str]]:
    """Statically validate supported project Cargo commands and derive their exact capabilities."""

    for tok in tokens[1:]:
        if tok.lower() in UNINTEGRATED_TOOL_TOKENS:
            return frozenset(), [
                f"unintegrated tool/subcommand {tok!r} cannot be declared as an active verification gate in {entry!r}"
            ]

    if len(tokens) < 4:
        return frozenset(), [f"incomplete cargo verification command: {entry!r}"]

    toolchain = tokens[1]
    if toolchain not in ALLOWED_CARGO_TOOLCHAINS:
        return frozenset(), [
            f"cargo verification command must pin toolchain {sorted(ALLOWED_CARGO_TOOLCHAINS)}, "
            f"got {toolchain!r} in {entry!r}"
        ]

    subcmd = tokens[2]
    if subcmd not in ALLOWED_CARGO_SUBCOMMANDS:
        return frozenset(), [f"unsupported cargo subcommand {subcmd!r} in {entry!r}"]

    is_dev = toolchain == f"+{EXPECTED_DEV_TOOLCHAIN}"
    is_msrv = toolchain == f"+{EXPECTED_MSRV_TOOLCHAIN}"
    rest = tokens[3:]

    if rest.count("--") > 1:
        return frozenset(), [f"multiple '--' separators in cargo command {entry!r}"]
    if "--" in rest:
        sep_idx = rest.index("--")
        cargo_args = rest[:sep_idx]
        pass_args = rest[sep_idx + 1 :]
        if not pass_args:
            return frozenset(), [f"trailing '--' with no arguments in cargo command {entry!r}"]
    else:
        cargo_args = rest
        pass_args = []

    if subcmd == "fmt":
        if is_msrv:
            return frozenset(), [f"cargo fmt requires dev toolchain +{EXPECTED_DEV_TOOLCHAIN} in {entry!r}"]
        valid_fmt = (cargo_args == ["--all"] and pass_args == ["--check"]) or (
            cargo_args == ["--all", "--check"] and pass_args == []
        )
        if not valid_fmt:
            return frozenset(), [
                f"unsupported cargo fmt arguments in {entry!r} "
                "(expected 'cargo +1.100.1 fmt --all -- --check' or '--all --check')"
            ]
        return frozenset({"format_check"}), []

    if subcmd == "metadata":
        if is_msrv:
            return frozenset(), [
                f"cargo metadata check expects dev toolchain +{EXPECTED_DEV_TOOLCHAIN} in {entry!r}"
            ]
        if pass_args:
            return frozenset(), [f"cargo metadata does not accept '--' arguments in {entry!r}"]
        parsed, errs = _parse_cargo_scope_and_flags(
            subcmd=subcmd,
            cargo_args=cargo_args,
            entry=entry,
            allow_workspace=False,
            allowed_bool_flags=frozenset({"--locked", "--no-deps"}),
            allow_format_version_flag=True,
            repo_root=repo_root,
        )
        if parsed["package"] is not None:
            errs.append(f"cargo metadata does not accept '-p/--package' in {entry!r}")
        if parsed["format_version"] != "1":
            errs.append(f"cargo metadata command must specify '--format-version 1' in {entry!r}")
        return (frozenset({"metadata_check"}) if not errs else frozenset()), errs

    if subcmd == "check":
        if pass_args:
            return frozenset(), [f"cargo check does not accept '--' arguments in {entry!r}"]
        parsed, errs = _parse_cargo_scope_and_flags(
            subcmd=subcmd,
            cargo_args=cargo_args,
            entry=entry,
            allow_workspace=True,
            allowed_bool_flags=frozenset({"--locked"}),
            target_bool_flags=frozenset({"--all-targets", "--lib", "--bins", "--tests"}),
            repo_root=repo_root,
        )
        if not parsed["workspace"] and parsed["package"] is None:
            errs.append(f"cargo check must specify '--workspace' or '-p <pkg>' in {entry!r}")
        if errs:
            return frozenset(), errs
        return frozenset({"compile_check"} if is_dev else {"msrv_compile_check"}), []

    if subcmd == "clippy":
        if is_msrv:
            return frozenset(), [
                f"cargo clippy requires dev toolchain +{EXPECTED_DEV_TOOLCHAIN} in {entry!r}"
            ]
        parsed, errs = _parse_cargo_scope_and_flags(
            subcmd=subcmd,
            cargo_args=cargo_args,
            entry=entry,
            allow_workspace=True,
            allowed_bool_flags=frozenset({"--locked"}),
            target_bool_flags=frozenset({"--all-targets", "--lib", "--bins", "--tests"}),
            repo_root=repo_root,
        )
        if not parsed["workspace"] and parsed["package"] is None:
            errs.append(f"cargo clippy must specify '--workspace' or '-p <pkg>' in {entry!r}")
        if pass_args not in ([], ["-D", "warnings"]):
            errs.append(
                f"unsupported cargo clippy pass-through args {pass_args!r} in {entry!r} "
                "(only empty or '-- -D warnings' is allowed; lints must come from Cargo.toml)"
            )
        if errs:
            return frozenset(), errs
        # This token is the actual project gate. A single package, libs only, or
        # relaxed warnings cannot prove the same thing as the scheduled command.
        if (not parsed["workspace"] or parsed["target_selector"] != "--all-targets"
                or "--locked" not in parsed["flags"] or pass_args != ["-D", "warnings"]):
            return frozenset(), [
                f"workspace_clippy requires --workspace --all-targets --locked -- -D warnings in {entry!r}"
            ]
        return frozenset({"compile_check", "workspace_clippy"}), []

    if subcmd == "test":
        if pass_args:
            return frozenset(), [f"unsupported cargo test pass-through args {pass_args!r} in {entry!r}"]
        parsed, errs = _parse_cargo_scope_and_flags(
            subcmd=subcmd,
            cargo_args=cargo_args,
            entry=entry,
            allow_workspace=True,
            allowed_bool_flags=frozenset({"--locked", "--no-run", "--release"}),
            target_bool_flags=frozenset({"--all-targets", "--doc", "--lib", "--tests"}),
            allow_test_name_flag=True,
            allow_manifest_path_flag=True,
            repo_root=repo_root,
        )
        if not parsed["workspace"] and parsed["package"] is None:
            errs.append(f"cargo test must specify '--workspace' or '-p <pkg>' in {entry!r}")
        flags_set = parsed["flags"]
        assert isinstance(flags_set, set)
        selector = parsed["target_selector"]
        is_release = "--release" in flags_set
        is_ecosystem = bool(parsed["ecosystem"])
        if "--no-run" in flags_set and selector == "--doc":
            errs.append(f"cargo test cannot combine '--doc' with '--no-run' in {entry!r}")
        if errs:
            return frozenset(), errs

        if "--no-run" in flags_set:
            # --no-run compiles tests without executing them; never counts as running tests.
            return frozenset({"compile_check"} if is_dev else {"msrv_compile_check"}), []

        pkg_name = parsed["package"]
        assert pkg_name is None or isinstance(pkg_name, str)
        selected_pkgs = (
            (KNOWN_ECOSYSTEM_PACKAGES if is_ecosystem else KNOWN_WORKSPACE_PACKAGES)
            if parsed["workspace"]
            else frozenset({pkg_name})
        )

        if selector == "--doc":
            return (
                frozenset(
                    doctest_capability(
                        p,
                        release_mode=is_release,
                        msrv=is_msrv,
                        ecosystem=is_ecosystem,
                    )
                    for p in selected_pkgs
                    if p is not None
                ),
                [],
            )
        if selector == "--lib":
            return (
                frozenset(
                    unit_test_capability(
                        p,
                        release_mode=is_release,
                        msrv=is_msrv,
                        ecosystem=is_ecosystem,
                    )
                    for p in selected_pkgs
                    if p is not None
                ),
                [],
            )

        test_target = parsed["test_target"]
        target_specs = (
            REQUIRED_ECOSYSTEM_TEST_TARGETS if is_ecosystem else REQUIRED_RUST_TEST_TARGETS
        )
        if test_target is not None:
            matched = [
                spec
                for spec in target_specs
                if spec.package == pkg_name and spec.target_name == test_target
            ]
            if not matched:
                return frozenset(), [
                    f"unregistered integration test target {pkg_name!r}::{test_target!r} in {entry!r}"
                ]
            spec = matched[0]
            dev_caps = {spec.capability_for_profile(release_mode=is_release)}
            if is_dev:
                return frozenset(dev_caps), []
            return frozenset(f"msrv_{c}" for c in dev_caps), []

        # Scope-accurate & profile-accurate integration test capabilities for a single cargo command.
        target_caps = _cargo_rust_test_capabilities(
            repo_root,
            package_name=None if parsed["workspace"] else pkg_name,
            release_mode=is_release,
            ecosystem=is_ecosystem,
        )
        unit_caps = {
            unit_test_capability(
                p,
                release_mode=is_release,
                msrv=is_msrv,
                ecosystem=is_ecosystem,
            )
            for p in selected_pkgs
            if p is not None
        }
        doc_caps = {
            doctest_capability(
                p,
                release_mode=is_release,
                msrv=is_msrv,
                ecosystem=is_ecosystem,
            )
            for p in selected_pkgs
            if p is not None
        }
        msrv_suite_cap = (
            ("ecosystem_msrv_release_tests" if is_release else "ecosystem_msrv_tests")
            if is_ecosystem
            else ("msrv_release_tests" if is_release else "msrv_tests")
        )
        # A package-level command only proves the named package's tests.
        suite = frozenset({msrv_suite_cap}) if parsed["workspace"] else frozenset()
        if selector in ("--all-targets", "--tests"):
            if is_dev:
                return frozenset(unit_caps) | target_caps, []
            return (
                suite
                | frozenset(unit_caps)
                | frozenset(f"msrv_{c}" for c in target_caps),
                [],
            )
        if is_dev:
            return frozenset(unit_caps) | frozenset(doc_caps) | target_caps, []
        return (
            suite
            | frozenset(unit_caps)
            | frozenset(doc_caps)
            | frozenset(f"msrv_{c}" for c in target_caps),
            [],
        )

    if subcmd == "doc":
        if is_msrv:
            return frozenset(), [
                f"cargo doc requires dev toolchain +{EXPECTED_DEV_TOOLCHAIN} in {entry!r}"
            ]
        if pass_args:
            return frozenset(), [f"cargo doc does not accept '--' arguments in {entry!r}"]
        parsed, errs = _parse_cargo_scope_and_flags(
            subcmd=subcmd,
            cargo_args=cargo_args,
            entry=entry,
            allow_workspace=True,
            allowed_bool_flags=frozenset({"--locked", "--no-deps"}),
            repo_root=repo_root,
        )
        if not parsed["workspace"] and parsed["package"] is None:
            errs.append(f"cargo doc must specify '--workspace' or '-p <pkg>' in {entry!r}")
        if errs:
            return frozenset(), errs
        return frozenset({"rust_doc_build"}), []

    if subcmd == "run":
        if is_msrv:
            return frozenset(), [
                f"cargo run smoke check expects dev toolchain +{EXPECTED_DEV_TOOLCHAIN} in {entry!r}"
            ]
        parsed, errs = _parse_cargo_scope_and_flags(
            subcmd=subcmd,
            cargo_args=cargo_args,
            entry=entry,
            allow_workspace=False,
            allowed_bool_flags=frozenset({"--locked", "--quiet"}),
            repo_root=repo_root,
        )
        if parsed["package"] is None:
            errs.append(f"cargo run must specify '-p <pkg>' in {entry!r}")
        elif parsed["package"] not in KNOWN_BIN_PACKAGES:
            errs.append(
                f"package {parsed['package']!r} has no binary target for cargo run in {entry!r} "
                f"(binary packages: {sorted(KNOWN_BIN_PACKAGES)})"
            )
        if errs:
            return frozenset(), errs
        return frozenset({"cli_smoke_run"}), []

    return frozenset(), [f"unsupported cargo subcommand {subcmd!r} in {entry!r}"]


def _validate_verification_entry(
    entry: str,
    repo_root: Path | None,
) -> tuple[str | None, frozenset[str], list[str]]:
    """Statically validate a verification entry (path or allowlisted command) and return capabilities.

    Never executes shell commands.
    """

    errors: list[str] = []
    if not entry.strip():
        return None, frozenset(), ["empty verification entry"]

    if SHELL_META_RE.search(entry):
        return None, frozenset(), [f"forbidden shell metacharacter in verification entry: {entry!r}"]

    if " " not in entry:
        if SCHEME_RE.match(entry):
            return (
                None,
                frozenset(),
                [f"verification entry must be a local path or supported command, not URL: {entry!r}"],
            )
        posix = entry.replace("\\", "/")
        if posix.startswith("/") or ".." in posix.split("/"):
            return None, frozenset(), [f"verification path escapes repository root: {entry!r}"]
        if repo_root is not None and not (repo_root / entry).exists():
            return None, frozenset(), [f"verification path does not exist: {entry}"]
        return "path", frozenset(), []

    try:
        tokens = shlex.split(entry, posix=True)
    except ValueError as exc:
        return None, frozenset(), [f"unparseable verification command {entry!r}: {exc}"]

    if not tokens:
        return None, frozenset(), [f"empty verification command {entry!r}"]

    prog = tokens[0]
    if prog == "python":
        if len(tokens) >= 3 and tokens[1] == "-B" and tokens[2] == "scripts/verify.py":
            if repo_root is not None and not (repo_root / "scripts/verify.py").is_file():
                errors.append("verification command references missing script 'scripts/verify.py'")
            flags = tokens[3:]
            for flag_err in validate_verify_cli_flags(flags):
                errors.append(f"{flag_err} in command {entry!r}")
            if "--list-rules" in flags:
                errors.append(
                    f"'--list-rules' only prints rule metadata and is not a runnable verification gate in {entry!r}"
                )
            if errors:
                return "verify_cmd", frozenset(), errors
            if not flags:
                return "verify_cmd", _all_verify_capabilities(repo_root), []
            caps: set[str] = set()
            for fl in flags:
                caps.update(_phase_capabilities(fl, repo_root))
            return "verify_cmd", frozenset(caps), []

        if (
            len(tokens) in (7, 8)
            and tokens[1:6] == ["-B", "-m", "unittest", "discover", "-s"]
            and tokens[6] == "scripts/tests"
            and (len(tokens) == 7 or tokens[7] == "-v")
        ):
            if repo_root is not None and not (repo_root / "scripts/tests").is_dir():
                errors.append("verification command references missing directory 'scripts/tests'")
            return "unittest_cmd", (frozenset({"verifier_self_tests_raw"}) if not errors else frozenset()), errors

        return None, frozenset(), [f"unsupported or unknown Python verification command: {entry!r}"]

    if prog == "cargo":
        caps, cargo_errs = _validate_cargo_command(tokens, entry, repo_root)
        return "cargo_cmd", caps, cargo_errs

    return None, frozenset(), [f"unrecognized verification command or path with spaces: {entry!r}"]


def _evaluate_verification_entries(
    entries: list[str] | tuple[str, ...],
    repo_root: Path | None,
) -> tuple[frozenset[str], list[str]]:
    """Validate every entry and return the union of real verification capabilities covered."""

    caps: set[str] = set()
    errors: list[str] = []
    for entry in entries:
        _, entry_caps, entry_errs = _validate_verification_entry(entry, repo_root)
        errors.extend(entry_errs)
        caps.update(entry_caps)
    return frozenset(caps), errors


def _validate_methods_against_capabilities(
    methods: tuple[str, ...],
    caps: frozenset[str],
    context: str,
) -> list[str]:
    """Ensure every declared automated verification method is genuinely backed by capabilities."""

    errors: list[str] = []
    for method in methods:
        if method == "人工评审":
            continue
        backing = _method_backing_capabilities(method)
        if not backing:
            errors.append(
                f"{context} declares verification method {method!r}, which has no active integrated gate in this repository"
            )
            continue
        if not (caps & backing):
            errors.append(
                f"{context} declares verification method {method!r} without matching real capability "
                f"(covered: {sorted(caps)})"
            )
    return errors


def _validate_mapping_table(
    lines: list[str],
    ordered_rules: Sequence[RuleRecord],
    rules_by_id: dict[str, RuleRecord],
    repo_root: Path | None,
    *,
    check_baseline_contracts: bool = True,
) -> list[str]:
    """Cross-check Appendix / Section 5 gate mapping table against formal rules and real capabilities."""

    errors: list[str] = []
    section_idx: int | None = None
    section_heading = ""
    fence: str | None = None
    for idx, line in enumerate(lines):
        fence, toggled = _update_fence(line, fence)
        if toggled or fence is not None:
            continue
        stripped = line.strip()
        if stripped in MAPPING_SECTION_HEADINGS:
            section_idx = idx
            section_heading = stripped
            break

    if section_idx is None:
        return [
            f"[Manual] Missing gate mapping section (expected one of {MAPPING_SECTION_HEADINGS})"
        ]

    table_lines: list[tuple[int, str]] = []
    in_table = False
    section_end_idx = len(lines)
    fence = None
    for offset, line in enumerate(lines[section_idx + 1 :], start=section_idx + 2):
        fence, toggled = _update_fence(line, fence)
        if toggled or fence is not None:
            continue
        if HEADING_RE.match(line):
            section_end_idx = offset - 1
            break
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            in_table = True
            table_lines.append((offset, stripped))
        elif in_table:
            break

    if len(table_lines) < 3:
        return [f"[Manual:{section_idx + 1}] Gate mapping table missing or empty under '{section_heading}'"]

    header_cells = [c.strip() for c in table_lines[0][1].strip("|").split("|")]
    has_methods_col = len(header_cells) >= 6 and header_cells[:3] == ["规则 ID", "约束等级", "验证方式"]
    legacy_header = len(header_cells) >= 5 and header_cells[:3] == ["规则 ID", "约束等级", "已接入的实际验证入口"]
    if not has_methods_col and not legacy_header:
        return [
            f"[Manual:{table_lines[0][0]}] Unexpected gate mapping table header: {header_cells!r}"
        ]

    seen_mapped: set[str] = set()
    for line_no, row_text in table_lines[2:]:
        cells = [c.strip() for c in row_text.strip("|").split("|")]
        min_cols = 6 if has_methods_col else 5
        if len(cells) < min_cols:
            errors.append(f"[Manual:{line_no}] Malformed gate mapping row: {row_text!r}")
            continue

        id_match = SINGLE_BACKTICK_RE.match(cells[0])
        if not id_match or not RULE_ID_RE.match(id_match.group(1)):
            errors.append(
                f"[Manual:{line_no}] Invalid rule ID cell in gate mapping table: {cells[0]!r}"
            )
            continue
        rid = id_match.group(1)

        if rid in seen_mapped:
            errors.append(f"[Manual:{line_no}] Duplicate rule ID {rid!r} in gate mapping table")
            continue
        seen_mapped.add(rid)

        rule = rules_by_id.get(rid)
        if rule is None:
            errors.append(
                f"[Manual:{line_no}] Gate mapping table references unknown/undefined rule ID {rid!r}"
            )
            continue

        table_level = cells[1]
        if table_level != rule.level:
            errors.append(
                f"[Manual:{line_no}] Gate mapping table level for {rid} is {table_level!r}, "
                f"but formal rule defines {rule.level!r}"
            )

        if has_methods_col:
            table_methods, tm_errs = _parse_strict_backtick_list(
                cells[2], "、", f"gate mapping verification methods for {rid}"
            )
            for tme in tm_errs:
                errors.append(f"[Manual:{line_no}] {tme}")
            if table_methods:
                invalid_tm = [m for m in table_methods if m not in VALID_VERIFICATION_METHODS]
                if invalid_tm:
                    errors.append(
                        f"[Manual:{line_no}] Mapping {rid} has invalid verification method(s): {', '.join(invalid_tm)}"
                    )
                elif set(table_methods) != set(rule.verification_methods):
                    errors.append(
                        f"[Manual:{line_no}] Mapping {rid} verification methods {table_methods} "
                        f"do not match formal rule methods {list(rule.verification_methods)}"
                    )
            entry_cell = cells[3]
            auto_scope_cell = cells[4]
            manual_cell = cells[5]
        else:
            entry_cell = cells[2]
            auto_scope_cell = cells[3]
            manual_cell = cells[4]

        # Reject placeholder stubs & false unintegrated-tool claims in every mapping row cell.
        for col_label, col_text in (
            ("entry/focus", entry_cell),
            ("automated-coverage", auto_scope_cell),
            ("manual-boundary", manual_cell),
        ):
            errors.extend(
                _validate_honest_text(
                    col_text,
                    f"[Manual:{line_no}] Mapping {rid} ({col_label})",
                    is_manual_only=rule.is_manual_only,
                )
            )

        if rule.is_manual_only:
            # Pure manual-review rule in mapping table: must state concrete inspection focus and
            # must NOT disguise automated commands as verification gates.
            if COMMAND_LIKE_IN_MANUAL_RE.search(entry_cell):
                errors.append(
                    f"[Manual:{line_no}] Mapping {rid} is pure 人工评审 and must not claim automated command {entry_cell!r}"
                )
            if len(entry_cell) < 8:
                errors.append(
                    f"[Manual:{line_no}] Mapping {rid} must specify concrete manual inspection focus"
                )
            if len(manual_cell) < 8:
                errors.append(
                    f"[Manual:{line_no}] Mapping {rid} must specify manual review boundary"
                )
            if "无" not in auto_scope_cell and "未接入" not in auto_scope_cell and "人工" not in auto_scope_cell:
                errors.append(
                    f"[Manual:{line_no}] Mapping {rid} is pure 人工评审 and automated-coverage column must state no automated gate"
                )
            continue

        table_entries, parse_errs = _parse_strict_backtick_list(
            entry_cell, "、", f"gate mapping verification entries for {rid}"
        )
        for pe in parse_errs:
            errors.append(f"[Manual:{line_no}] {pe}")

        table_caps, entry_errs = _evaluate_verification_entries(table_entries, repo_root)
        for ee in entry_errs:
            errors.append(f"[Manual:{line_no}] Mapping {rid}: {ee}")

        if not table_caps:
            errors.append(
                f"[Manual:{line_no}] Mapping {rid} must include at least one valid runnable verification command"
            )
        else:
            errors.extend(
                _validate_methods_against_capabilities(
                    rule.verification_methods,
                    table_caps,
                    f"[Manual:{line_no}] Mapping {rid}",
                )
            )
            if check_baseline_contracts and rid in REQUIRED_RULE_CAPABILITIES:
                required_caps = REQUIRED_RULE_CAPABILITIES[rid]
                missing_caps = sorted(required_caps - table_caps)
                if missing_caps:
                    errors.append(
                        f"[Manual:{line_no}] Mapping {rid} lacks required verification capability(ies): "
                        f"{', '.join(missing_caps)} (covered: {sorted(table_caps)})"
                    )
            rule_caps = frozenset(rule.command_capabilities)
            if rule_caps and table_caps != rule_caps:
                errors.append(
                    f"[Manual:{line_no}] Mapping {rid} verification capabilities {sorted(table_caps)} "
                    f"do not exactly match formal rule capabilities {sorted(rule_caps)}"
                )

    missing_in_table = sorted(set(rules_by_id) - seen_mapped)
    if missing_in_table:
        errors.append(
            f"[Manual] Formal rule(s) missing from gate mapping table: {', '.join(missing_in_table)}"
        )

    # Read-only deterministic check of the generated Appendix table block (P3-R1-04 / P4-A).
    section_slice = lines[section_idx:section_end_idx]
    start_positions = [
        section_idx + i
        for i, l in enumerate(section_slice)
        if l.strip() == APPENDIX_START_MARKER
    ]
    end_positions = [
        section_idx + i
        for i, l in enumerate(section_slice)
        if l.strip() == APPENDIX_END_MARKER
    ]

    if start_positions or end_positions:
        if len(start_positions) != 1 or len(end_positions) != 1 or end_positions[0] <= start_positions[0]:
            errors.append(
                "[Manual] Malformed generated Appendix markers "
                f"(found {len(start_positions)} start, {len(end_positions)} end)"
            )
        elif has_methods_col:
            actual_block = [l.rstrip() for l in lines[start_positions[0] + 1 : end_positions[0]]]
            expected_block = render_appendix_mapping_table(ordered_rules).splitlines()
            if actual_block != expected_block:
                diff_hint = ""
                for idx_line, (act, exp) in enumerate(zip(actual_block, expected_block), start=1):
                    if act != exp:
                        diff_hint = f" (first difference at table line {idx_line}: actual={act[:100]!r} vs expected={exp[:100]!r})"
                        break
                if not diff_hint:
                    diff_hint = f" (line count actual={len(actual_block)} vs expected={len(expected_block)})"
                errors.append(
                    "[Manual] Generated Appendix mapping table is out of sync with formal rules; "
                    f"run 'python -B scripts/generate.py'{diff_hint}"
                )
    elif check_baseline_contracts and has_methods_col and section_heading == MAPPING_SECTION_HEADINGS[0]:
        errors.append(
            "[Manual] Appendix mapping table must be wrapped in "
            f"{APPENDIX_START_MARKER} and {APPENDIX_END_MARKER} generated markers"
        )

    return errors


def parse_manual_text(
    text: str,
    repo_root: Path | None = None,
    required_rule_ids: tuple[str, ...] = REQUIRED_RULE_IDS,
    *,
    check_baseline_contracts: bool = True,
    check_mapping_table: bool = True,
) -> ManualParseResult:
    """Parse and strictly validate all formal rules and the Appendix / Section 5 mapping table."""

    lines = text.replace("\r\n", "\n").split("\n")
    errors: list[str] = []
    version: str | None = None

    fence: str | None = None
    for line in lines:
        fence, toggled = _update_fence(line, fence)
        if toggled or fence is not None:
            continue
        ver_match = VERSION_LINE_RE.match(line)
        if ver_match:
            version = ver_match.group(1).strip()
            break

    if not version:
        errors.append("[Manual] Missing authoritative version line '- **手册版本**：`<version>`'")

    blocks: list[tuple[str, str, int, str, str, list[tuple[int, str]]]] = []
    seen_ids: dict[str, int] = {}
    current_block: tuple[str, str, int, str, str, list[tuple[int, str]]] | None = None
    current_part = ""
    current_chapter = ""

    fence = None
    for idx, line in enumerate(lines, start=1):
        fence, toggled = _update_fence(line, fence)
        if toggled or fence is not None:
            if current_block is not None:
                current_block[5].append((idx, line))
            continue

        heading_match = HEADING_RE.match(line)
        if heading_match:
            hashes, heading_text = heading_match.group(1), heading_match.group(2)
            depth = len(hashes)
            if depth <= 3:
                if current_block is not None:
                    blocks.append(current_block)
                    current_block = None

                if depth == 2 and PART_HEADING_RE.match(heading_text):
                    current_part = heading_text
                    current_chapter = ""
                    continue

                if depth == 3 and not heading_text.startswith("RS-"):
                    if CHAPTER_HEADING_RE.match(heading_text) or heading_text.startswith("第"):
                        current_chapter = heading_text
                    continue

                if depth == 3 and heading_text.startswith("RS-"):
                    rule_match = RULE_HEADING_RE.match(heading_text)
                    if not rule_match:
                        errors.append(
                            f"[Manual:{idx}] Malformed rule heading '{heading_text}' "
                            "(expected '### RS-<DOMAIN>-<3-DIGITS>：<Title>')"
                        )
                        continue
                    rule_id, title = rule_match.group(1), rule_match.group(2).strip()
                    if rule_id in seen_ids:
                        errors.append(
                            f"[Manual:{idx}] Duplicate rule ID '{rule_id}' "
                            f"(previously defined at line {seen_ids[rule_id]})"
                        )
                        continue
                    seen_ids[rule_id] = idx
                    current_block = (rule_id, title, idx, current_part, current_chapter, [])
                    continue

        if current_block is not None:
            current_block[5].append((idx, line))

    if current_block is not None:
        blocks.append(current_block)

    records: list[RuleRecord] = []
    for rule_id, title, start_line, part_name, chapter_name, body_lines in blocks:
        meta: dict[str, str] = {}
        sections: dict[str, list[str]] = {}
        active_section: str | None = None
        in_meta_phase = True
        block_fence: str | None = None

        for line_no, raw_line in body_lines:
            block_fence, toggled = _update_fence(raw_line, block_fence)
            if toggled or block_fence is not None:
                if active_section is not None:
                    sections[active_section].append(raw_line)
                continue

            h_match = HEADING_RE.match(raw_line)
            if h_match and len(h_match.group(1)) == 4:
                sec_name = h_match.group(2).strip()
                in_meta_phase = False
                if sec_name not in REQUIRED_SECTIONS:
                    errors.append(
                        f"[Manual:{line_no}] Rule {rule_id} has unknown subsection '#### {sec_name}'"
                    )
                    active_section = None
                    continue
                if sec_name in sections:
                    errors.append(
                        f"[Manual:{line_no}] Rule {rule_id} has duplicate subsection '#### {sec_name}'"
                    )
                    active_section = None
                    continue
                sections[sec_name] = []
                active_section = sec_name
                continue

            if in_meta_phase:
                meta_match = META_LINE_RE.match(raw_line)
                if meta_match:
                    key = meta_match.group(1).strip()
                    value = meta_match.group(2).strip()
                    if key not in ALLOWED_META_KEYS:
                        errors.append(
                            f"[Manual:{line_no}] Rule {rule_id} has unknown metadata key '{key}'"
                        )
                    elif key in meta:
                        errors.append(
                            f"[Manual:{line_no}] Rule {rule_id} has duplicate metadata key '{key}'"
                        )
                    else:
                        meta[key] = value
                    continue
                if raw_line.strip():
                    errors.append(
                        f"[Manual:{line_no}] Rule {rule_id} has unexpected text before '#### 要求': {raw_line.strip()}"
                    )
            elif active_section is not None:
                sections[active_section].append(raw_line)

        missing_meta = [k for k in ALWAYS_REQUIRED_META_KEYS if k not in meta]
        if missing_meta:
            errors.append(
                f"[Manual:{start_line}] Rule {rule_id} missing metadata fields: {', '.join(missing_meta)}"
            )

        missing_sections = [s for s in REQUIRED_SECTIONS if s not in sections]
        if missing_sections:
            errors.append(
                f"[Manual:{start_line}] Rule {rule_id} missing subsections: {', '.join(missing_sections)}"
            )

        section_texts: dict[str, str] = {}
        for sec_name, sec_lines in sections.items():
            joined = "\n".join(sec_lines).strip()
            if not joined:
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} subsection '#### {sec_name}' must not be empty"
                )
            section_texts[sec_name] = joined

        # 1. Strict Rule ID field match.
        raw_meta_id = meta.get("规则 ID", "").strip()
        meta_id_match = SINGLE_BACKTICK_RE.match(raw_meta_id)
        if not meta_id_match or meta_id_match.group(1) != rule_id:
            errors.append(
                f"[Manual:{start_line}] Rule {rule_id} metadata '规则 ID' ({raw_meta_id!r}) "
                f"must be strictly '`{rule_id}`'"
            )

        # 2. Constraint level.
        level = meta.get("约束等级", "")
        if level not in VALID_LEVELS:
            errors.append(
                f"[Manual:{start_line}] Rule {rule_id} has invalid constraint level {level!r}"
            )
        elif check_baseline_contracts and rule_id in EXPECTED_RULE_LEVELS:
            expected_level = EXPECTED_RULE_LEVELS[rule_id]
            if level != expected_level:
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} constraint level must be {expected_level!r}, "
                    f"got {level!r}"
                )

        # 3. Scenes.
        scenes, scene_errs = _parse_strict_backtick_list(meta.get("适用场景", ""), "、", "适用场景")
        for se in scene_errs:
            errors.append(f"[Manual:{start_line}] Rule {rule_id}: {se}")
        if scenes:
            invalid_scenes = [s for s in scenes if s not in VALID_SCENES]
            if invalid_scenes:
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} has invalid scenes: {', '.join(invalid_scenes)}"
                )
            if len(set(scenes)) != len(scenes):
                errors.append(f"[Manual:{start_line}] Rule {rule_id} has duplicate scenes")

        # 4. Evidence categories.
        evidence, ev_errs = _parse_strict_backtick_list(meta.get("规则依据", ""), "、", "规则依据")
        for ee in ev_errs:
            errors.append(f"[Manual:{start_line}] Rule {rule_id}: {ee}")
        if evidence:
            invalid_evidence = [e for e in evidence if e not in VALID_EVIDENCE]
            if invalid_evidence:
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} has invalid evidence categories: "
                    f"{', '.join(invalid_evidence)}"
                )
            if len(set(evidence)) != len(evidence):
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} has duplicate evidence categories"
                )

        # 5. Structured version scope.
        raw_scope = meta.get("版本作用域", "")
        parsed_scope, scope_errs = _parse_version_scope(
            raw_scope,
            rule_id=rule_id,
            check_baseline_contracts=check_baseline_contracts,
        )
        for spe in scope_errs:
            errors.append(f"[Manual:{start_line}] Rule {rule_id}: {spe}")

        # 6. Verification methods + entries / manual review requirements.
        raw_methods = meta.get("验证方式", "")
        methods, vm_errs = _parse_strict_backtick_list(raw_methods, "、", "验证方式")
        for vme in vm_errs:
            errors.append(f"[Manual:{start_line}] Rule {rule_id}: {vme}")
        if methods:
            invalid_vm = [m for m in methods if m not in VALID_VERIFICATION_METHODS]
            if invalid_vm:
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} has invalid verification method(s): "
                    f"{', '.join(invalid_vm)}"
                )
            if len(set(methods)) != len(methods):
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} has duplicate verification methods"
                )

        methods_tuple = tuple(methods)
        is_manual_only = methods_tuple == ("人工评审",)
        has_automated_method = any(m in AUTOMATED_VERIFICATION_METHODS for m in methods_tuple)

        verification_entries: list[str] = []
        body_caps: frozenset[str] = frozenset()
        manual_review_req = meta.get("人工检查要求", "").strip()
        automation_coverage = meta.get("自动化覆盖", "").strip()

        if is_manual_only:
            if check_baseline_contracts and rule_id in REQUIRED_RULE_CAPABILITIES:
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} has required automated baseline capability(ies) "
                    f"{sorted(REQUIRED_RULE_CAPABILITIES[rule_id])} and cannot be downgraded to pure 人工评审"
                )
            if "验证入口" in meta:
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} is pure 人工评审 and must declare "
                    f"'人工检查要求' instead of automated '验证入口'"
                )
            if "自动化覆盖" in meta:
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} is pure 人工评审 and must not declare '自动化覆盖'"
                )
            if not manual_review_req:
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} is pure 人工评审 and must specify '人工检查要求'"
                )
            else:
                errors.extend(
                    _validate_manual_review_text(manual_review_req, f"[Manual:{start_line}] Rule {rule_id}")
                )
        elif has_automated_method:
            if "验证入口" not in meta:
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} declares automated verification method(s) "
                    f"{[m for m in methods_tuple if m != '人工评审']} and must specify '验证入口'"
                )
            else:
                verification_entries, ve_parse_errs = _parse_strict_backtick_list(
                    meta.get("验证入口", ""), "、", "验证入口"
                )
                for vpe in ve_parse_errs:
                    errors.append(f"[Manual:{start_line}] Rule {rule_id}: {vpe}")

                body_caps, entry_errs = _evaluate_verification_entries(verification_entries, repo_root)
                for ve in entry_errs:
                    errors.append(f"[Manual:{start_line}] Rule {rule_id}: {ve}")

                if not body_caps:
                    errors.append(
                        f"[Manual:{start_line}] Rule {rule_id} must include at least one valid runnable verification command"
                    )
                else:
                    errors.extend(
                        _validate_methods_against_capabilities(
                            methods_tuple,
                            body_caps,
                            f"[Manual:{start_line}] Rule {rule_id}",
                        )
                    )
                    if check_baseline_contracts and rule_id in REQUIRED_RULE_CAPABILITIES:
                        required_caps = REQUIRED_RULE_CAPABILITIES[rule_id]
                        missing_caps = sorted(required_caps - body_caps)
                        if missing_caps:
                            errors.append(
                                f"[Manual:{start_line}] Rule {rule_id} verification entries lack required capability(ies): "
                                f"{', '.join(missing_caps)} (covered: {sorted(body_caps)})"
                            )
            if automation_coverage:
                if len(automation_coverage) < 8:
                    errors.append(
                        f"[Manual:{start_line}] Rule {rule_id} '自动化覆盖' is too short ({len(automation_coverage)} chars)"
                    )
                errors.extend(
                    _validate_honest_text(
                        automation_coverage,
                        f"[Manual:{start_line}] Rule {rule_id} '自动化覆盖'",
                        is_manual_only=False,
                    )
                )
            elif check_baseline_contracts and APPENDIX_START_MARKER in text:
                errors.append(
                    f"[Manual:{start_line}] Rule {rule_id} declares automated method(s) and must specify '自动化覆盖'"
                )
            if manual_review_req:
                errors.extend(
                    _validate_manual_review_text(manual_review_req, f"[Manual:{start_line}] Rule {rule_id}")
                )

        # 7. Automation boundary description.
        automation_boundary = meta.get("自动化边界", "")
        if len(automation_boundary) < 10:
            errors.append(
                f"[Manual:{start_line}] Rule {rule_id} automation boundary description is missing or too short"
            )
        else:
            errors.extend(
                _validate_honest_text(
                    automation_boundary,
                    f"[Manual:{start_line}] Rule {rule_id} '自动化边界'",
                    is_manual_only=is_manual_only,
                )
            )

        records.append(
            RuleRecord(
                rule_id=rule_id,
                title=title,
                level=level,
                part=part_name,
                chapter=chapter_name,
                scenes=tuple(scenes),
                version_scope=raw_scope,
                version_scope_parsed=parsed_scope,
                evidence=tuple(evidence),
                verification_methods=methods_tuple,
                verification_entries=tuple(verification_entries),
                automation_coverage=automation_coverage,
                manual_review_requirements=manual_review_req,
                command_capabilities=tuple(sorted(body_caps)),
                verification_capabilities=tuple(sorted(body_caps & REQUIRED_RULE_CAPABILITIES.get(rule_id, frozenset()))),
                automation_boundary=automation_boundary,
                line_number=start_line,
                sections=section_texts,
            )
        )

    rules_by_id = {r.rule_id: r for r in records}
    if check_baseline_contracts and required_rule_ids == REQUIRED_RULE_IDS:
        for rid in sorted(ALLOCATED_IDS - RETIRED_RULE_IDS - rules_by_id.keys()):
            errors.append(f"[Manual] Permanent rule ID missing or renumbered: {rid}")
        for rid in sorted(RETIRED_RULE_IDS & rules_by_id.keys()):
            errors.append(f"[Manual] Retired rule ID reused: {rid}")
        for rule in records:
            if rule.is_manual_only:
                continue
            needed = REQUIRED_RULE_CAPABILITIES.get(rule.rule_id)
            if not needed:
                errors.append(f"[Manual] {rule.rule_id} needs a registered evidence contract")
                continue
            errors.extend(_validate_methods_against_capabilities(
                rule.verification_methods, needed, f"[Manual] {rule.rule_id} evidence contract"
            ))
            for entry in rule.verification_entries:
                if entry.startswith(("cargo ", "python ")):
                    _, supplied, _ = _validate_verification_entry(entry, repo_root)
                    if not supplied & needed:
                        errors.append(f"[Manual] {rule.rule_id} unrelated command: {entry}")
    for req_id in required_rule_ids:
        if req_id not in rules_by_id:
            errors.append(f"[Manual] Required rule ID missing: {req_id}")

    if check_mapping_table:
        errors.extend(
            _validate_mapping_table(
                lines,
                records,
                rules_by_id,
                repo_root,
                check_baseline_contracts=check_baseline_contracts,
            )
        )

    return ManualParseResult(version=version, rules=tuple(records), errors=tuple(errors))


def parse_manual_file(
    repo_root: Path,
    required_rule_ids: tuple[str, ...] = REQUIRED_RULE_IDS,
    *,
    check_baseline_contracts: bool = True,
    check_mapping_table: bool = True,
) -> ManualParseResult:
    manual_path = repo_root / MANUAL_FILENAME
    if not manual_path.is_file():
        return ManualParseResult(
            version=None,
            rules=(),
            errors=(f"[Manual] Missing authoritative manual file: {MANUAL_FILENAME}",),
        )
    text = manual_path.read_text(encoding="utf-8")
    return parse_manual_text(
        text,
        repo_root=repo_root,
        required_rule_ids=required_rule_ids,
        check_baseline_contracts=check_baseline_contracts,
        check_mapping_table=check_mapping_table,
    )


def github_slug(heading_text: str) -> str:
    """Generate GitHub-style heading anchor slug supporting Unicode/CJK headings."""

    clean = re.sub(r"<[^>]+>", "", heading_text)
    clean = re.sub(r"`([^`]*)`", r"\1", clean).strip().lower()
    chars: list[str] = []
    for ch in clean:
        if ch in (" ", "-", "_"):
            chars.append("-" if ch == " " else ch)
            continue
        cat = unicodedata.category(ch)
        if cat[0] in ("L", "N"):
            chars.append(ch)
    return "".join(chars)


def collect_markdown_slugs(md_path: Path) -> set[str]:
    slugs: set[str] = set()
    counts: dict[str, int] = {}
    fence: str | None = None
    for line in md_path.read_text(encoding="utf-8").splitlines():
        fence, toggled = _update_fence(line, fence)
        if toggled or fence is not None:
            continue
        anchor = re.fullmatch(r'<a id="([a-z0-9-]+)"></a>', line)
        if anchor:
            slugs.add(anchor[1])
        match = HEADING_RE.match(line)
        if match:
            base = github_slug(match.group(2))
            prev = counts.get(base, 0)
            counts[base] = prev + 1
            slugs.add(base if prev == 0 else f"{base}-{prev}")
    return slugs


def _strip_inline_code_outside_links(line: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        after = line[match.end() :]
        if re.match(r"^\s*\]\(", after):
            return match.group(0)
        return " " * (match.end() - match.start())

    return re.sub(r"`+[^`]+`+", _replace, line)


def verify_markdown_links(repo_root: Path, rel_paths: list[str]) -> tuple[int, list[str]]:
    """Verify local relative Markdown links and target heading anchors."""

    errors: list[str] = []
    slug_cache: dict[Path, set[str]] = {}
    checked = 0

    def _get_slugs(path: Path) -> set[str]:
        if path not in slug_cache:
            slug_cache[path] = collect_markdown_slugs(path)
        return slug_cache[path]

    for rel_path in rel_paths:
        abs_path = repo_root / rel_path
        if not abs_path.is_file():
            errors.append(f"[Links] Missing markdown file: {rel_path}")
            continue
        base_dir = abs_path.parent
        self_slugs = _get_slugs(abs_path)
        fence: str | None = None

        for line_no, line in enumerate(abs_path.read_text(encoding="utf-8").splitlines(), start=1):
            fence, toggled = _update_fence(line, fence)
            if toggled or fence is not None:
                continue

            cleaned = _strip_inline_code_outside_links(line)
            for match in LINK_RE.finditer(cleaned):
                raw_url = match.group(1).strip("<>")
                checked += 1
                if SCHEME_RE.match(raw_url):
                    if not re.match(r"^(?:https?|mailto):", raw_url, re.IGNORECASE):
                        errors.append(
                            f"[Links] {rel_path}:{line_no} unsupported URL scheme: {raw_url}"
                        )
                    continue
                if raw_url.startswith("#"):
                    anchor = unquote(raw_url[1:])
                    if anchor not in self_slugs:
                        errors.append(
                            f"[Links] {rel_path}:{line_no} broken self-anchor: {raw_url}"
                        )
                    continue

                rel_part, _, hash_part = raw_url.partition("#")
                target_abs = (base_dir / unquote(rel_part)).resolve()
                if not target_abs.is_relative_to(repo_root.resolve()):
                    errors.append(f"[Links] {rel_path}:{line_no} target outside document root: {raw_url}")
                    continue
                if not target_abs.exists():
                    errors.append(
                        f"[Links] {rel_path}:{line_no} missing local target: {raw_url}"
                    )
                    continue
                if hash_part and target_abs.is_file() and target_abs.suffix.lower() == ".md":
                    anchor = unquote(hash_part)
                    if anchor not in _get_slugs(target_abs):
                        errors.append(
                            f"[Links] {rel_path}:{line_no} broken target anchor: {raw_url}"
                        )

    return checked, errors
