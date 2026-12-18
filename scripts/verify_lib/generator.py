"""Unified deterministic SSOT artifact generator and zero-drift checker (P4-A)."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
import tempfile
from pathlib import Path
import re
from urllib.parse import unquote, quote

from . import (
    EXPECTED_DEV_TOOLCHAIN,
    EXPECTED_EDITION,
    EXPECTED_MSRV_TOOLCHAIN,
    MANUAL_FILENAME,
)
from .manual import (
    APPENDIX_END_MARKER,
    APPENDIX_START_MARKER,
    HEADING_RE,
    RULE_HEADING_RE,
    RuleRecord,
    _update_fence,
    extract_manual_inspection_focus,
    github_slug,
    parse_manual_text,
    render_appendix_mapping_table,
)

GITHUB_REPO_URL = "https://github.com/zhanglx-kiko/modern-rust-guidelines"
I18N_EN_REL_PATH = "docs/i18n/rules-en.json"
AI_AGENTS_REL_PATH = "ai/AGENTS.md"
AI_INDEX_START_MARKER = "<!-- GENERATED:AI_RULE_INDEX:START -->"
AI_INDEX_END_MARKER = "<!-- GENERATED:AI_RULE_INDEX:END -->"
EN_REF_REL_PATH = "site/en/rule-reference.md"
SKILL_REFS_DIR = "skills/modern-rust-guidelines/references"
SITE_GUIDE_DIR = "site/guide"
SITE_SIDEBAR_REL_PATH = "site/.vitepress/generated-sidebar.mjs"

LEVEL_EN_MAP: dict[str, str] = {
    "【强制】": "Mandatory (`【强制】`)",
    "【推荐】": "Recommended (`【推荐】`)",
    "【参考】": "Reference (`【参考】`)",
}

METHOD_EN_MAP: dict[str, str] = {
    "编译诊断": "Compile Diagnostics",
    "静态检查": "Static Checks",
    "运行期测试": "Runtime Tests",
    "文档测试": "Doctests",
    "性能基准": "Benchmarks",
    "人工评审": "Human Review",
}

PART_SLICE_SPECS: tuple[tuple[str, str, str], ...] = (
    ("第一篇 基础编码规约", "01-core-coding.md", "Part I — Core Coding (Ch 1–4)"),
    ("第二篇 类型与抽象设计", "02-types-traits-errors.md", "Part II — Types, Traits & Errors (Ch 5–7)"),
    ("第三篇 内存与资源管理", "03-memory-resources.md", "Part III — Memory & Resources (Ch 8–9)"),
    ("第四篇 并发与异步", "04-concurrency-async.md", "Part IV — Concurrency & Async (Ch 10–12)"),
    ("第五篇 底层与跨语言工程", "05-unsafe-ffi-macros.md", "Part V — Unsafe, FFI & Macros (Ch 13–15)"),
    ("第六篇 API 与工程治理", "06-api-cargo-governance.md", "Part VI — Public API & Cargo (Ch 16–17)"),
    ("第七篇 企业工程实践", "07-enterprise-testing.md", "Part VII — Enterprise & Testing (Ch 18–21)"),
    ("第八篇 AI 智能体协同编码", "08-ai-collaboration.md", "Part VIII — AI Collaborative Coding (Ch 22)"),
)

CHAPTER_NUM_RE = re.compile(r"^第(\d+)章\s+(.+)$")
CODE_OR_LINK_RE = re.compile(
    r"(?P<code>`+[^`]*`+)(?!\]\()|(?P<label>!?\[(?:[^\[\]]|\[[^\]]*\])*\])\((?P<url><[^>]+>|[^)\s]+)\)"
)
RAW_ANGLE_RE = re.compile(r"<(/?[A-Za-z'_\u4e00-\u9fff][^>\n]*)>")
ALLOWED_HTML_TAGS = frozenset({"br", "hr", "sub", "sup", "kbd", "details", "summary", "a"})


@dataclass(frozen=True)
class GenerationPlan:
    files: dict[str, str]
    managed_dirs: dict[str, frozenset[str]]
    errors: tuple[str, ...]


def _normalize_lf(text: str) -> str:
    clean = text.replace("\r\n", "\n").replace("\r", "\n")
    if clean and not clean.endswith("\n"):
        clean += "\n"
    return clean


def _replace_marker_block(
    source_text: str,
    start_marker: str,
    end_marker: str,
    replacement_body: str,
    context: str,
) -> tuple[str | None, list[str]]:
    """Deterministically replace lines strictly between start and end markers."""

    lines = source_text.replace("\r\n", "\n").split("\n")
    starts = [i for i, l in enumerate(lines) if l.strip() == start_marker]
    ends = [i for i, l in enumerate(lines) if l.strip() == end_marker]
    markers = [line.strip() for line in lines if line.strip().startswith("<!-- GENERATED:")]
    if (markers != [start_marker, end_marker] or len(starts) != 1 or len(ends) != 1
            or ends[0] <= starts[0]):
        return None, [
            f"[Generate] {context} must contain exactly one valid marker pair "
            f"{start_marker} .. {end_marker} (found starts={len(starts)}, ends={len(ends)})"
        ]

    body_lines = replacement_body.replace("\r\n", "\n").rstrip("\n").split("\n")
    updated = lines[: starts[0] + 1] + body_lines + lines[ends[0] :]
    return "\n".join(updated), []


def _escape_vue_generics_line(line: str) -> str:
    """Escape raw angle-bracket Rust generics/placeholders outside inline code spans for VitePress/Vue."""

    if "<" not in line:
        return line
    # Split line preserving inline code spans (`...`) and HTML comments (`<!-- ... -->`).
    parts = re.split(r"(`+[^`]*`+|<!--.*?-->)", line)
    out: list[str] = []
    for part in parts:
        if not part:
            continue
        if (part.startswith("`") and part.endswith("`")) or (
            part.startswith("<!--") and part.endswith("-->")
        ):
            out.append(part)
            continue

        def _repl(match: re.Match[str]) -> str:
            inner = match.group(1)
            # Keep markdown autolinks (`<https://...>`) and explicit safe HTML tags intact.
            if inner.startswith(("http://", "https://", "mailto:")):
                return match.group(0)
            tag_head = inner.lstrip("/").split()[0].rstrip("/").lower()
            if tag_head in ALLOWED_HTML_TAGS:
                return match.group(0)
            return f"&lt;{inner}&gt;"

        out.append(RAW_ANGLE_RE.sub(_repl, part))
    return "".join(out)


def escape_markdown_for_vitepress(md_text: str) -> str:
    """Escape raw angle brackets outside fenced code blocks and inline code spans."""

    lines = md_text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    fence: str | None = None
    for line in lines:
        fence, toggled = _update_fence(line, fence)
        if toggled or fence is not None:
            out.append(line)
        else:
            out.append(_escape_vue_generics_line(line))
    return _normalize_lf("\n".join(out))


def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def source_digest(rule: RuleRecord) -> str:
    """Review meaning-bearing inputs only. Exclude positions, derivations and prose layout."""
    fields = [rule.title, rule.sections["要求"], rule.sections["例外与边界"],
              rule.automation_boundary, rule.automation_coverage, rule.manual_review_requirements,
              rule.version_scope, *rule.verification_methods, *rule.verification_entries]
    normalized = [" ".join(field.split()) for field in fields]
    return hashlib.sha256(json.dumps(normalized, ensure_ascii=False).encode()).hexdigest()


def _load_and_validate_en_i18n(
    repo_root: Path,
    rules: tuple[RuleRecord, ...],
) -> tuple[dict[str, object] | None, list[str]]:
    i18n_path = repo_root / I18N_EN_REL_PATH
    if not i18n_path.is_file():
        return None, [f"[Generate] Missing English translation resource: {I18N_EN_REL_PATH}"]

    try:
        data = json.loads(i18n_path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    except ValueError as exc:
        return None, [f"[Generate] Invalid JSON in {I18N_EN_REL_PATH}: {exc}"]

    if not isinstance(data, dict):
        return None, [f"[Generate] {I18N_EN_REL_PATH} top-level must be a JSON object"]

    errors: list[str] = []
    parts_map = data.get("parts")
    chapters_map = data.get("chapters")
    rules_map = data.get("rules")

    if not isinstance(parts_map, dict) or not isinstance(chapters_map, dict) or not isinstance(rules_map, dict):
        return None, [
            f"[Generate] {I18N_EN_REL_PATH} must contain 'parts', 'chapters', and 'rules' objects"
        ]

    expected_parts = {r.part for r in rules if r.part}
    expected_chapters = {r.chapter for r in rules if r.chapter}
    if set(data) - {"_comment", "parts", "chapters", "rules"}:
        errors.append("[Generate] Unknown translation metadata")
    for labels, expected in ((parts_map, expected_parts), (chapters_map, expected_chapters)):
        if set(labels) != expected or any(not isinstance(v, str) or len(v.strip()) < 6 or
                                         re.search(r"\b(?:todo|tbd|placeholder)\b", v, re.I) for v in labels.values()):
            errors.append("[Generate] Invalid English part/chapter translations")
    digests = {r.rule_id: source_digest(r) for r in rules}
    expected_ids = set(digests)
    actual_ids = set(rules_map.keys())

    missing_parts = sorted(expected_parts - set(parts_map.keys()))
    if missing_parts:
        errors.append(f"[Generate] {I18N_EN_REL_PATH} missing English part title(s): {missing_parts}")
    missing_chapters = sorted(expected_chapters - set(chapters_map.keys()))
    if missing_chapters:
        errors.append(
            f"[Generate] {I18N_EN_REL_PATH} missing English chapter title(s): {missing_chapters}"
        )

    missing_ids = sorted(expected_ids - actual_ids)
    if missing_ids:
        errors.append(
            f"[Generate] {I18N_EN_REL_PATH} missing English translation(s) for rule ID(s): {missing_ids}"
        )
    ghost_ids = sorted(actual_ids - expected_ids)
    if ghost_ids:
        errors.append(
            f"[Generate] {I18N_EN_REL_PATH} contains ghost/unknown rule ID(s) not in Chinese SSOT: {ghost_ids}"
        )

    for rid in sorted(expected_ids & actual_ids):
        entry = rules_map[rid]
        if not isinstance(entry, dict):
            errors.append(f"[Generate] {I18N_EN_REL_PATH} entry for {rid} must be an object")
            continue
        forbidden_present = sorted(set(entry) - {"title", "summary", "exception", "source_sha256"})
        if entry.get("source_sha256") != digests[rid]:
            errors.append(f"[Generate] {rid} requires English review. Compare Chinese source, then confirm "
                          f"source_sha256={digests[rid]} explicitly in {I18N_EN_REL_PATH}")
        if forbidden_present:
            errors.append(
                f"[Generate] {I18N_EN_REL_PATH} entry for {rid} duplicates SSOT metadata key(s) "
                f"{forbidden_present} (must inherit from Chinese manual)"
            )
        for req_key in ("title", "summary", "exception"):
            val = entry.get(req_key)
            if (not isinstance(val, str) or len(val.strip()) < 6 or not re.search(r"[a-zA-Z]{3}", val)
                    or re.search(r"\b(?:TODO|FIXME|TBD|placeholder|lorem ipsum)\b|待补|待翻译", val, re.I)):
                errors.append(
                    f"[Generate] {I18N_EN_REL_PATH} entry for {rid} missing or too-short '{req_key}'"
                )

    # A stale review still permits read-only drift diagnostics for every dependent file.
    if any("requires English review" not in error for error in errors):
        return None, errors
    return data, errors


def _compute_rule_stats(rules: tuple[RuleRecord, ...]) -> dict[str, object]:
    level_counts: dict[str, int] = {"【强制】": 0, "【推荐】": 0, "【参考】": 0}
    method_counts: dict[str, int] = {
        "编译诊断": 0,
        "静态检查": 0,
        "运行期测试": 0,
        "文档测试": 0,
        "性能基准": 0,
        "人工评审": 0,
    }
    manual_only = 0
    for r in rules:
        if r.level in level_counts:
            level_counts[r.level] += 1
        for m in r.verification_methods:
            if m in method_counts:
                method_counts[m] += 1
        if r.is_manual_only:
            manual_only += 1
    return {
        "total": len(rules),
        "parts": len({r.part for r in rules}),
        "chapters": len({r.chapter for r in rules}),
        "level_counts": level_counts,
        "method_counts": method_counts,
        "manual_only": manual_only,
        "automated_or_hybrid": len(rules) - manual_only,
    }


def _render_english_rule_reference(
    version: str,
    rules: tuple[RuleRecord, ...],
    i18n: dict[str, object],
) -> str:
    stats = _compute_rule_stats(rules)
    lvl = stats["level_counts"]
    mc = stats["method_counts"]
    assert isinstance(lvl, dict) and isinstance(mc, dict)

    parts_en = i18n["parts"]
    chapters_en = i18n["chapters"]
    rules_en = i18n["rules"]
    assert isinstance(parts_en, dict) and isinstance(chapters_en, dict) and isinstance(rules_en, dict)

    # Map each chapter to its VitePress Chinese chapter route for clean cross-linking.
    chapter_route_map: dict[str, str] = {}
    for r in rules:
        m = CHAPTER_NUM_RE.match(r.chapter)
        if m:
            chapter_route_map[r.chapter] = f"/guide/chapter-{int(m.group(1)):02d}"

    out: list[str] = [
        "---",
        f"title: Full Rule Reference ({len(rules)} Rules)",
        "description: Deterministic English rule reference derived from the authoritative Chinese Modern Rust Guidelines manual.",
        "---",
        "",
        "<!-- GENERATED BY scripts/generate.py — DO NOT EDIT MANUALLY -->",
        "",
        "# Modern Rust Guidelines — Complete Rule Reference",
        "",
        f"- **Manual Version**: `{version}` (working draft, not yet released as `1.0.0`)",
        f"- **Engineering Baseline**: `Edition {EXPECTED_EDITION}` / `MSRV {EXPECTED_MSRV_TOOLCHAIN}` / Pinned Dev Toolchain `{EXPECTED_DEV_TOOLCHAIN}` / `Cargo Resolver 3`",
        f"- **Rule Count**: **{stats['total']}** formal rules across {stats['parts']} parts and {stats['chapters']} chapters "
        f"(Mandatory `【强制】`: **{lvl['【强制】']}**, Recommended `【推荐】`: **{lvl['【推荐】']}**, Reference `【参考】`: **{lvl['【参考】']}**)",
        f"- **Verification Breakdown**: Automated/Hybrid: **{stats['automated_or_hybrid']}**, Pure Human Review: **{stats['manual_only']}** "
        f"(Compile Diagnostics: `{mc['编译诊断']}`, Static Checks: `{mc['静态检查']}`, Runtime Tests: `{mc['运行期测试']}`, "
        f"Doctests: `{mc['文档测试']}`, Benchmarks: `{mc['性能基准']}` *(not integrated)*, Human Review: `{mc['人工评审']}`)",
        "",
        "> **SSOT & Overlap Notice**: All rule IDs, levels, scenes, version scopes, verification methods, and automated capabilities on this page are inherited deterministically from the authoritative Chinese manual (`现代 Rust 开发手册（凌霄版）.md`). Because a rule may combine multiple verification methods, method counts overlap and must never be summed directly.",
        "",
        "## Quick Index by Rule ID",
        "",
        "| Rule ID | Level | Verification Methods | Title (EN) |",
        "| --- | --- | --- | --- |",
    ]

    for r in rules:
        en_entry = rules_en[r.rule_id]
        assert isinstance(en_entry, dict)
        methods_en = ", ".join(f"`{METHOD_EN_MAP.get(m, m)}`" for m in r.verification_methods)
        anchor = r.rule_id.lower()
        title_cell = str(en_entry["title"]).replace("|", "\\|")
        out.append(
            f"| [`{r.rule_id}`](#{anchor}) | {LEVEL_EN_MAP[r.level]} | {methods_en} | {title_cell} |"
        )

    current_part = ""
    current_chapter = ""
    for r in rules:
        if r.part != current_part:
            current_part = r.part
            out.extend(["", "---", "", f"## {parts_en[current_part]}"])
        if r.chapter != current_chapter:
            current_chapter = r.chapter
            zh_route = chapter_route_map.get(current_chapter, "/guide/overview")
            out.extend(
                [
                    "",
                    f"### {chapters_en[current_chapter]}",
                    "",
                    f"*Chinese authoritative chapter*: [{current_chapter}]({zh_route})",
                ]
            )

        en_entry = rules_en[r.rule_id]
        assert isinstance(en_entry, dict)
        anchor = r.rule_id.lower()
        zh_route = chapter_route_map.get(r.chapter, "/guide/overview")
        scenes_str = ", ".join(f"`{s}`" for s in r.scenes)
        evidence_str = ", ".join(f"`{e}`" for e in r.evidence)
        methods_str = ", ".join(f"`{METHOD_EN_MAP.get(m, m)} ({m})`" for m in r.verification_methods)

        out.extend(
            [
                "",
                f"#### {r.rule_id}: {en_entry['title']} {{#{anchor}}}",
                "",
                f"- **Level**: {LEVEL_EN_MAP[r.level]} | **Scenes**: {scenes_str} | **Evidence**: {evidence_str}",
                f"- **Version Scope**: {r.version_scope}",
                f"- **Verification Methods**: {methods_str}",
                f"- **Requirement Summary**: {en_entry['summary']}",
                f"- **Exceptions & Scope**: {en_entry['exception']}",
            ]
        )
        if r.is_manual_only:
            out.append("- **Automation Status**: Pure human review (no automated gate claimed)")
        else:
            entries_str = ", ".join(f"`{e}`" for e in r.verification_entries)
            caps_str = ", ".join(f"`{c}`" for c in r.verification_capabilities)
            out.append(f"- **Active Verification Entries**: {entries_str}")
            out.append(f"- **Required Evidence (static contract)**: {caps_str}")
        out.append(f"- **Chinese SSOT Rule**: [{r.rule_id}：{r.title}]({zh_route}#{anchor})")

    return escape_markdown_for_vitepress("\n".join(out))


def _render_ai_rule_index(version: str, rules: tuple[RuleRecord, ...]) -> str:
    stats = _compute_rule_stats(rules)
    lvl = stats["level_counts"]
    assert isinstance(lvl, dict)
    rows = [
        f"> 基线版本：`{version}` ｜ 正式规则总数：**{stats['total']}** 条"
        f"（【强制】{lvl['【强制】']} / 【推荐】{lvl['【推荐】']} / 【参考】{lvl['【参考】']}；"
        f"含自动化/混合 {stats['automated_or_hybrid']} 条，纯人工评审 {stats['manual_only']} 条）",
        "",
        "| 规则 ID | 等级 | 章节 | 规则标题 | 验证方式 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in rules:
        methods_str = "、".join(f"`{m}`" for m in r.verification_methods)
        title_cell = r.title.replace("|", "\\|")
        chap_short = r.chapter.split(" ", 1)[0] if " " in r.chapter else r.chapter
        rows.append(f"| `{r.rule_id}` | {r.level} | {chap_short} | {title_cell} | {methods_str} |")
    return "\n".join(rows)


def _render_skill_references(
    version: str,
    rules: tuple[RuleRecord, ...],
) -> dict[str, str]:
    stats = _compute_rule_stats(rules)
    lvl = stats["level_counts"]
    mc = stats["method_counts"]
    assert isinstance(lvl, dict) and isinstance(mc, dict)

    part_to_file = {part: fname for part, fname, _ in PART_SLICE_SPECS}
    generated: dict[str, str] = {}

    # 1. Master 00-rule-index.md
    idx_lines: list[str] = [
        "<!-- GENERATED BY scripts/generate.py — DO NOT EDIT MANUALLY -->",
        "",
        f"# Modern Rust Guidelines — Complete {len(rules)}-Rule Index (`v{version}`)",
        "",
        f"- **Authoritative Source**: Root Chinese manual (`{MANUAL_FILENAME}`, version `{version}`)",
        f"- **Baseline**: `Edition {EXPECTED_EDITION}` / `MSRV {EXPECTED_MSRV_TOOLCHAIN}` / Pinned Dev `{EXPECTED_DEV_TOOLCHAIN}` / `Cargo Resolver 3`",
        f"- **Totals**: **{stats['total']}** rules "
        f"(【强制】 `{lvl['【强制】']}`, 【推荐】 `{lvl['【推荐】']}`, 【参考】 `{lvl['【参考】']}`; "
        f"automated/hybrid `{stats['automated_or_hybrid']}`, pure manual `{stats['manual_only']}`)",
        f"- **Verification Methods (overlapping counts, do NOT sum)**: "
        f"`编译诊断={mc['编译诊断']}`, `静态检查={mc['静态检查']}`, `运行期测试={mc['运行期测试']}`, "
        f"`文档测试={mc['文档测试']}`, `性能基准={mc['性能基准']}` (unintegrated), `人工评审={mc['人工评审']}`",
        "",
        "## Topic Slices",
        "",
        "| Slice File | Scope | Rule Count |",
        "| --- | --- | --- |",
    ]
    for part_zh, fname, label_en in PART_SLICE_SPECS:
        part_count = sum(1 for r in rules if r.part == part_zh)
        idx_lines.append(f"| [`{fname}`](./{fname}) | {label_en} ({part_zh}) | {part_count} |")

    idx_lines.extend(
        [
            "",
            f"## All {len(rules)} Rules",
            "",
            "| Rule ID | Level | Scenes | Verification Methods | Slice | Title |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for r in rules:
        slice_file = part_to_file[r.part]
        scenes_str = "、".join(f"`{s}`" for s in r.scenes)
        methods_str = "、".join(f"`{m}`" for m in r.verification_methods)
        title_cell = r.title.replace("|", "\\|")
        idx_lines.append(
            f"| [`{r.rule_id}`](./{slice_file}#{r.rule_id.lower()}) | {r.level} | {scenes_str} | "
            f"{methods_str} | `{slice_file}` | {title_cell} |"
        )
    generated[f"{SKILL_REFS_DIR}/00-rule-index.md"] = _normalize_lf("\n".join(idx_lines))

    # Preserve links inside a standalone copy. Only source artifacts point outside it.
    routes = {github_slug("四、AI 前置执行协议"): "../SKILL.md#preflight"}
    for rule in rules:
        target = f"./{part_to_file[rule.part]}#{rule.rule_id.lower()}"
        routes[rule.rule_id.lower()] = target
        routes[github_slug(f"{rule.rule_id}：{rule.title}")] = target

    for part_zh, fname, label_en in PART_SLICE_SPECS:
        part_rules = [r for r in rules if r.part == part_zh]
        lines: list[str] = [
            "<!-- GENERATED BY scripts/generate.py — DO NOT EDIT MANUALLY -->",
            "",
            f"# {label_en} — {part_zh}",
            "",
            "以下路径和验证命令属于原规范仓库。下游请按本项目清单、工具链和授权选择等效检查。",
            "",
            f"- **Manual Version**: `{version}` | **Rules in Slice**: `{len(part_rules)}` | [Back to {len(rules)}-Rule Index](./00-rule-index.md)",
            "",
        ]
        current_chapter = ""
        for r in part_rules:
            if r.chapter != current_chapter:
                current_chapter = r.chapter
                lines.extend([f"## {current_chapter}", ""])

            scenes_str = "、".join(f"`{s}`" for s in r.scenes)
            ev_str = "、".join(f"`{e}`" for e in r.evidence)
            vm_str = "、".join(f"`{m}`" for m in r.verification_methods)
            lines.extend(
                [
                    f'<a id="{r.rule_id.lower()}"></a>',
                    "",
                    f"### {r.rule_id}：{r.title}",
                    "",
                    f"- **规则 ID**：`{r.rule_id}` | **约束等级**：{r.level} | **适用场景**：{scenes_str}",
                    f"- **版本作用域**：{r.version_scope} | **规则依据**：{ev_str}",
                    f"- **验证方式**：{vm_str}",
                ]
            )
            if r.is_manual_only:
                lines.append(f"- **人工检查要求**：{r.manual_review_requirements}")
            else:
                entries_str = "、".join(f"`{e}`" for e in r.verification_entries)
                lines.append(f"- **验证入口**：{entries_str}")
                if r.automation_coverage:
                    lines.append(f"- **自动化覆盖**：{r.automation_coverage}")
            lines.append(f"- **自动化边界**：{r.automation_boundary}")
            lines.append("")
            lines.append("#### 核心要求")
            lines.append("")
            lines.append(r.sections.get("要求", "").strip())
            lines.append("")
            lines.append("#### 例外与边界")
            lines.append("")
            lines.append(r.sections.get("例外与边界", "").strip())
            lines.append("")
            lines.extend(["#### 参考资料", "", r.sections["参考资料"].strip().removesuffix("---").rstrip(), "", "---", ""])

        body = _rewrite_site_links("\n".join(lines).rstrip() + "\n", slug_to_route=routes, standalone=True)
        generated[f"{SKILL_REFS_DIR}/{fname}"] = _normalize_lf(body)

    return generated


def _rewrite_site_links(
    text: str,
    *,
    slug_to_route: dict[str, str],
    standalone: bool = False,
) -> str:
    """Rewrite manual-internal and local repo links to valid VitePress / GitHub URLs."""

    lines = text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    fence: str | None = None

    def _map_url(raw_url: str) -> str:
        if standalone and raw_url == "./00-rule-index.md":
            return raw_url
        if raw_url.startswith(("http://", "https://", "mailto:", "/")):
            return raw_url
        if raw_url.startswith("#"):
            anchor = unquote(raw_url[1:])
            if anchor in slug_to_route:
                return slug_to_route[anchor]
            return raw_url

        rel_part, _, hash_part = raw_url.partition("#")
        decoded_rel = unquote(rel_part).lstrip("./")
        if decoded_rel == MANUAL_FILENAME:
            if hash_part:
                anchor = unquote(hash_part)
                if anchor in slug_to_route:
                    return slug_to_route[anchor]
            return "/guide/overview"

        # Map key repo docs to VitePress site routes where present.
        site_doc_routes = {
            "README.md": "/",
            "README_EN.md": "/en/",
            "CHANGELOG.md": "/changelog",
            "docs/ide-integration.md": "/ide",
            "configs/README.md": "/configs",
            "ai/AGENTS.md": "/ai",
            "skills/README.md": "/skill",
        }
        if not standalone and decoded_rel in site_doc_routes and not hash_part:
            return site_doc_routes[decoded_rel]

        # Link real repository source files/dirs to GitHub blob/tree on main branch.
        is_dir = decoded_rel.endswith("/")
        kind = "tree" if is_dir else "blob"
        clean_path = decoded_rel.rstrip("/")
        url = f"{GITHUB_REPO_URL}/{kind}/main/{clean_path}"
        if hash_part:
            url += f"#{hash_part}"
        return url

    for line in lines:
        fence, toggled = _update_fence(line, fence)
        if toggled or fence is not None:
            out.append(line)
            continue

        def _repl(m: re.Match[str]) -> str:
            if m.group("code") is not None:
                return m.group("code")
            label = m.group("label")
            raw_target = m.group("url")
            stripped = raw_target.strip("<>")
            mapped = _map_url(stripped)
            return f"{label}({mapped})"

        out.append(CODE_OR_LINK_RE.sub(_repl, line))
    return "\n".join(out)


def _add_explicit_rule_anchors(text: str) -> str:
    """Append stable lowercase `{#rs-xxx-nnn}` anchors to formal rule headings for VitePress."""

    lines = text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    fence: str | None = None
    for line in lines:
        fence, toggled = _update_fence(line, fence)
        if toggled or fence is not None:
            out.append(line)
            continue
        hm = HEADING_RE.match(line)
        if hm and len(hm.group(1)) == 3:
            rm = RULE_HEADING_RE.match(hm.group(2))
            if rm:
                rid = rm.group(1)
                out.append(f"### {hm.group(2)} {{#{rid.lower()}}}")
                continue
        out.append(line)
    return "\n".join(out)


def _render_vitepress_guide_pages(
    updated_manual_text: str,
    rules: tuple[RuleRecord, ...],
) -> tuple[dict[str, str], str]:
    """Split the authoritative Chinese manual into overview + chapter pages + appendix + sidebar."""

    lines = updated_manual_text.replace("\r\n", "\n").split("\n")

    # Locate top-level sections: Overview (start..first Part), Chapters, Appendix..EOF.
    chapter_spans: list[tuple[int, str, str, int, int]] = []  # (num, part, title, start_idx, end_idx)
    first_part_idx: int | None = None
    appendix_idx: int | None = None
    current_part = ""
    raw_chapters: list[tuple[int, str, str, int]] = []

    fence: str | None = None
    for idx, line in enumerate(lines):
        fence, toggled = _update_fence(line, fence)
        if toggled or fence is not None:
            continue
        hm = HEADING_RE.match(line)
        if not hm:
            continue
        depth = len(hm.group(1))
        title = hm.group(2).strip()
        if depth == 2 and title.startswith("附录："):
            appendix_idx = idx
            break
        if depth == 2 and re.match(r"^第[一二三四五六七八九十]+篇\s+", title):
            if first_part_idx is None:
                first_part_idx = idx
            current_part = title
            continue
        if depth == 3:
            cm = CHAPTER_NUM_RE.match(title)
            if cm:
                raw_chapters.append((int(cm.group(1)), current_part, title, idx))

    if (first_part_idx is None or appendix_idx is None or not raw_chapters
            or len({n for n, *_ in raw_chapters}) != len(raw_chapters)
            or {title for _, _, title, _ in raw_chapters} != {r.chapter for r in rules}):
        raise ValueError("Missing or duplicate chapter, part or appendix")

    for i, (num, part_title, chap_title, start_i) in enumerate(raw_chapters):
        end_i = raw_chapters[i + 1][3] if i + 1 < len(raw_chapters) else appendix_idx
        # Trim trailing Part heading belonging to the next chapter if present.
        while end_i > start_i and (
            not lines[end_i - 1].strip()
            or lines[end_i - 1].strip() == "---"
            or re.match(r"^##\s+第[一二三四五六七八九十]+篇\s+", lines[end_i - 1])
        ):
            end_i -= 1
        chapter_spans.append((num, part_title, chap_title, start_i, end_i))

    # Build slug -> VitePress route mapping for every part, chapter, and rule!
    slug_to_route: dict[str, str] = {
        github_slug("三、凡例与规则体系"): "/guide/overview#conventions",
        github_slug("四、AI 前置执行协议"): "/guide/overview#ai-protocol",
        github_slug("附录：可执行规则字典与自动化门禁映射"): "/guide/appendix",
        github_slug("权威参考资料汇总"): "/guide/appendix#权威参考资料汇总",
    }
    first_chap_by_part: dict[str, str] = {}
    for num, part_title, chap_title, _, _ in chapter_spans:
        route = f"/guide/chapter-{num:02d}"
        if part_title not in first_chap_by_part:
            first_chap_by_part[part_title] = route
            slug_to_route[github_slug(part_title)] = route
        slug_to_route[github_slug(chap_title)] = route

    for r in rules:
        cm = CHAPTER_NUM_RE.match(r.chapter)
        if cm:
            route = f"/guide/chapter-{int(cm.group(1)):02d}"
            full_slug = github_slug(f"{r.rule_id}：{r.title}")
            slug_to_route[full_slug] = f"{route}#{r.rule_id.lower()}"
            slug_to_route[r.rule_id.lower()] = f"{route}#{r.rule_id.lower()}"

    pages: dict[str, str] = {}

    # 1. Overview page
    overview_body = "\n".join(lines[:first_part_idx]).rstrip()
    overview_body = _rewrite_site_links(overview_body, slug_to_route=slug_to_route)
    for title, anchor in (("三、凡例与规则体系", "conventions"), ("四、AI 前置执行协议", "ai-protocol")):
        overview_body = overview_body.replace(f"## {title}\n", f"## {title} {{#{anchor}}}\n")
    overview_page = "\n".join(
        [
            "---",
            "title: 手册总览、凡例与 AI 前置协议",
            "description: 《现代 Rust 开发手册（凌霄版）》定位、全书目录、规则体系、版本基线、验证边界与 AI 前置执行协议。",
            "---",
            "",
            "<!-- GENERATED BY scripts/generate.py — DO NOT EDIT MANUALLY -->",
            "",
            overview_body,
        ]
    )
    pages[f"{SITE_GUIDE_DIR}/overview.md"] = escape_markdown_for_vitepress(overview_page)

    # 2. Chapter pages
    sidebar_groups: list[dict[str, object]] = []
    part_order: list[str] = []
    part_items: dict[str, list[dict[str, str]]] = {}

    for num, part_title, chap_title, start_i, end_i in chapter_spans:
        chap_lines = lines[start_i:end_i]
        # Promote `### 第N章 ...` to `# 第N章 ...` as page H1, keep `### RS-...` as H2/H3 cleanly.
        promoted: list[str] = [f"# {chap_title}", "", f"> 所属篇目：{part_title}"]
        promoted.extend(chap_lines[1:])
        raw_chap = "\n".join(promoted)
        raw_chap = _add_explicit_rule_anchors(raw_chap)
        raw_chap = _rewrite_site_links(raw_chap, slug_to_route=slug_to_route)
        page_md = "\n".join(
            [
                "---",
                f"title: {chap_title}",
                f"description: {part_title} · {chap_title}",
                "---",
                "",
                "<!-- GENERATED BY scripts/generate.py — DO NOT EDIT MANUALLY -->",
                "",
                raw_chap,
            ]
        )
        rel_file = f"{SITE_GUIDE_DIR}/chapter-{num:02d}.md"
        pages[rel_file] = escape_markdown_for_vitepress(page_md)

        if part_title not in part_items:
            part_order.append(part_title)
            part_items[part_title] = []
        part_items[part_title].append({"text": chap_title, "link": f"/guide/chapter-{num:02d}"})

    # 3. Appendix & references page
    appendix_lines = lines[appendix_idx:]
    appendix_promoted = ["# 附录：可执行规则字典、自动化门禁映射与权威参考"] + appendix_lines[1:]
    appendix_raw = _rewrite_site_links("\n".join(appendix_promoted), slug_to_route=slug_to_route)
    appendix_page = "\n".join(
        [
            "---",
            f"title: 附录：{len(rules)} 条规则字典与自动化门禁映射",
            f"description: 全书 {len(rules)} 条正式规则单源自动生成门禁映射表与权威参考资料汇总。",
            "---",
            "",
            "<!-- GENERATED BY scripts/generate.py — DO NOT EDIT MANUALLY -->",
            "",
            appendix_raw,
        ]
    )
    pages[f"{SITE_GUIDE_DIR}/appendix.md"] = escape_markdown_for_vitepress(appendix_page)

    # 4. Deterministic sidebar JS module for VitePress
    sidebar_groups.append(
        {
            "text": "导览与总纲",
            "items": [
                {"text": "手册总览与凡例", "link": "/guide/overview"},
                {"text": "快速开始", "link": "/getting-started"},
                {"text": f"附录：{len(rules)} 条规则门禁映射", "link": "/guide/appendix"},
            ],
        }
    )
    for part_title in part_order:
        sidebar_groups.append(
            {
                "text": part_title,
                "collapsed": False,
                "items": part_items[part_title],
            }
        )

    rule_routes = {rule.rule_id.lower(): slug_to_route[rule.rule_id.lower()].split("#")[0] for rule in rules}
    sidebar_js = (
        "// GENERATED BY scripts/generate.py — DO NOT EDIT MANUALLY\n"
        f"export const ruleRoutes = {json.dumps(rule_routes, indent=2)};\n"
        f"export const zhGuideSidebar = {json.dumps(sidebar_groups, ensure_ascii=False, indent=2)};\n"
    )
    return pages, _normalize_lf(sidebar_js)


def _build_generation_plan(repo_root: Path) -> GenerationPlan:
    """Compute every derived file purely in memory from the Chinese SSOT manual."""

    manual_path = repo_root / MANUAL_FILENAME
    if not manual_path.is_file():
        return GenerationPlan(
            files={},
            managed_dirs={},
            errors=(f"[Generate] Missing authoritative manual: {MANUAL_FILENAME}",),
        )

    raw_manual = manual_path.read_text(encoding="utf-8")
    # Parse formal rules first without requiring the old Appendix to already match.
    parsed = parse_manual_text(
        raw_manual,
        repo_root=repo_root,
        check_baseline_contracts=True,
        check_mapping_table=False,
    )
    if parsed.errors:
        return GenerationPlan(files={}, managed_dirs={}, errors=parsed.errors)

    assert parsed.version is not None
    errors: list[str] = []
    out_files: dict[str, str] = {}

    # 1. Regenerate Appendix table inside the Chinese SSOT manual
    rendered_appendix = render_appendix_mapping_table(parsed.rules)
    updated_manual, app_errs = _replace_marker_block(
        raw_manual,
        APPENDIX_START_MARKER,
        APPENDIX_END_MARKER,
        rendered_appendix,
        MANUAL_FILENAME,
    )
    if app_errs or updated_manual is None:
        errors.extend(app_errs)
        return GenerationPlan(files={}, managed_dirs={}, errors=tuple(errors))

    # Re-validate the updated manual WITH full mapping table & SSOT checks enabled!
    revalidated = parse_manual_text(
        updated_manual,
        repo_root=repo_root,
        check_baseline_contracts=True,
        check_mapping_table=True,
    )
    if revalidated.errors:
        return GenerationPlan(files={}, managed_dirs={}, errors=revalidated.errors)
    out_files[MANUAL_FILENAME] = updated_manual

    # 2. English Rule Reference (`site/en/rule-reference.md`)
    i18n_data, i18n_errs = _load_and_validate_en_i18n(repo_root, parsed.rules)
    errors.extend(i18n_errs)
    if i18n_data is None:
        return GenerationPlan(files={}, managed_dirs={}, errors=tuple(errors))
    out_files[EN_REF_REL_PATH] = _render_english_rule_reference(
        parsed.version, parsed.rules, i18n_data
    )

    # 3. Downstream `ai/AGENTS.md` generated quick-index block
    ai_path = repo_root / AI_AGENTS_REL_PATH
    if not ai_path.is_file():
        errors.append(f"[Generate] Missing downstream AI template: {AI_AGENTS_REL_PATH}")
        return GenerationPlan(files={}, managed_dirs={}, errors=tuple(errors))
    ai_updated, ai_errs = _replace_marker_block(
        ai_path.read_text(encoding="utf-8"),
        AI_INDEX_START_MARKER,
        AI_INDEX_END_MARKER,
        _render_ai_rule_index(parsed.version, parsed.rules),
        AI_AGENTS_REL_PATH,
    )
    if ai_errs or ai_updated is None:
        errors.extend(ai_errs)
        return GenerationPlan(files={}, managed_dirs={}, errors=tuple(errors))
    out_files[AI_AGENTS_REL_PATH] = ai_updated

    if {r.part for r in parsed.rules} != {p for p, _, _ in PART_SLICE_SPECS}:
        raise ValueError("Review the Skill topic mapping for added, renamed or missing parts")
    # 4. Agent Skill references (`skills/modern-rust-guidelines/references/*.md`)
    skill_files = _render_skill_references(parsed.version, parsed.rules)
    out_files.update(skill_files)

    # 5. VitePress Chinese guide pages (`site/guide/*.md`) + sidebar module
    guide_pages, sidebar_js = _render_vitepress_guide_pages(updated_manual, parsed.rules)
    out_files.update(guide_pages)
    out_files[SITE_SIDEBAR_REL_PATH] = sidebar_js

    managed_dirs = {
        SKILL_REFS_DIR: frozenset(Path(p).name for p in skill_files),
        SITE_GUIDE_DIR: frozenset(Path(p).name for p in guide_pages),
    }

    stats = _compute_rule_stats(parsed.rules)
    counts = stats["level_counts"]
    total = len(parsed.rules)
    zh = (f"{stats['parts']} 篇 · {stats['chapters']} 章 · {total} 条正式规则。"
          + "、".join(f"{key}{n} 条" for key, n in counts.items())
          + f"。自动化或混合验证 {stats['automated_or_hybrid']} 条，纯人工评审 {stats['manual_only']} 条。")
    methods = "、".join(f"{key} `{n}`" for key, n in stats["method_counts"].items())
    en = (f"{total} rules across {stats['parts']} parts and {stats['chapters']} chapters. "
          f"{counts['【强制】']} mandatory, {counts['【推荐】']} recommended, {counts['【参考】']} for reference. "
          f"{stats['automated_or_hybrid']} automated or hybrid, {stats['manual_only']} manual only.")
    for path in STAT_PAGES:
        summary = en if path in ("README_EN.md", "site/en/index.md") else zh
        if path == "README.md":
            summary += f"\n\n按验证方式统计（可重叠）有{methods}。"
        original = (repo_root / path).read_text(encoding="utf-8")
        new, issues = _replace_marker_block(original, STATS_START, STATS_END, summary, path)
        if issues:
            errors.extend(issues)
        else:
            out_files[path] = new
    return GenerationPlan(files=out_files, managed_dirs=managed_dirs, errors=tuple(errors))


STAT_PAGES = ("README.md", "README_EN.md", "site/index.md", "site/en/index.md")
STATS_START = "<!-- GENERATED:STATS:START -->"
STATS_END = "<!-- GENERATED:STATS:END -->"
MANIFEST = "scripts/generated-files.json"
PARTIAL = {MANUAL_FILENAME, AI_AGENTS_REL_PATH, *STAT_PAGES}


def build_generation_plan(repo_root: Path) -> GenerationPlan:
    try:
        return _build_generation_plan(repo_root)
    except (OSError, ValueError, KeyError) as exc:
        return GenerationPlan({}, {}, (f"[Generate] Invalid inputs: {exc}",))


def _managed(path: str) -> bool:
    return (path in (SITE_SIDEBAR_REL_PATH, EN_REF_REL_PATH)
            or bool(re.fullmatch(r"site/guide/[\w-]+\.md|skills/modern-rust-guidelines/references/[\w-]+\.md", path)))


def _snapshot(root: Path, name: str) -> bytes | None:
    path = root / name
    if (path.resolve() != root.resolve() / name or not path.resolve().is_relative_to(root.resolve())
            or any(part.is_symlink() for part in (path, *path.parents) if part != root.parent)):
        raise ValueError(f"unexpected path alias: {name}")
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"expected regular file: {name}")
    return path.read_bytes()


def _prepare(root: Path):
    # Capture mixed-ownership documents before rendering. They must still be identical at commit.
    before = {name: _snapshot(root, name) for name in (*PARTIAL, MANIFEST, I18N_EN_REL_PATH)}
    for name in PARTIAL:
        if before[name] and b"\r" in before[name]:
            raise ValueError(f"{name}: expected LF; refusing to rewrite text outside generated markers")
    plan = build_generation_plan(root)
    if plan.errors and (not plan.files or any("requires English review" not in e for e in plan.errors)):
        return {}, before, [], list(plan.errors)
    if not (PARTIAL | {SITE_SIDEBAR_REL_PATH, EN_REF_REL_PATH}) <= plan.files.keys() or set(plan.managed_dirs) != {SKILL_REFS_DIR, SITE_GUIDE_DIR}:
        raise ValueError("incomplete generation plan")
    previous = json.loads(before[MANIFEST] or b"null", object_pairs_hook=unique_keys)
    if not isinstance(previous, dict) or any(not _managed(k) or not isinstance(v, str)
                                             or not re.fullmatch("[0-9a-f]{64}", v) for k, v in previous.items()):
        raise ValueError(f"invalid ownership record {MANIFEST}")
    errors = list(plan.errors)
    removed = []
    expected = {key: value.encode() for key, value in plan.files.items()}
    owned = {name: hashlib.sha256(data).hexdigest() for name, data in expected.items() if name not in PARTIAL}
    if not all(plan.managed_dirs.values()) or not all(plan.files.values()):
        raise ValueError("empty generated artifact or directory")
    for folder, names in plan.managed_dirs.items():
        if {f"{folder}/{name}" for name in names} != {n for n in owned if n.startswith(folder + "/")}:
            raise ValueError(f"inconsistent plan for {folder}")
        base = root / folder
        if base.is_symlink() or base.resolve() != root.resolve() / folder:
            raise ValueError(f"unexpected directory alias: {folder}")
        if base.is_dir():
            for child in base.iterdir():
                name = f"{folder}/{child.name}"
                if name not in previous and name not in owned:
                    errors.append(f"[Generated] Unowned entry {name}, preserved. Review and relocate manually.")
    for name in sorted(owned.keys() | previous.keys()):
        if not _managed(name):
            raise ValueError(f"unsafe generation target: {name}")
        data = before[name] = _snapshot(root, name)
        if data is None or data == expected.get(name):
            continue
        if (previous.get(name) != hashlib.sha256(data).hexdigest()
                or b"GENERATED BY scripts/generate.py" not in data):
            errors.append(f"[Generated] Conflict at {name}. Preserve edits and reconcile with the last generated version.")
        elif name not in owned:
            removed.append(name)
    expected[MANIFEST] = (json.dumps(owned, indent=2, sort_keys=True) + "\n").encode()
    return expected, before, removed, errors


def check_generated_artifacts(repo_root: Path) -> tuple[int, list[str]]:
    try:
        expected, before, stale, errors = _prepare(repo_root)
        errors.extend(f"[Generated] Stale owned artifact: {name}" for name in stale)
        for name, content in expected.items():
            if before[name] != content:
                errors.append(f"[Generated] {'Missing' if before[name] is None else 'Drift in'} {name}")
        return len(expected), errors
    except (ValueError, OSError) as exc:
        return 0, [f"[Generated] {exc}"]


def write_generated_artifacts(repo_root: Path) -> tuple[int, list[str], list[str]]:
    written = []
    try:
        expected, before, stale, errors = _prepare(repo_root)
        if errors:
            return 0, [], errors
        for name, data in before.items():
            if _snapshot(repo_root, name) != data:
                raise ValueError(f"input changed during planning: {name}")
        # Publish the ownership record last. Atomic per file, not a filesystem transaction.
        for name in [*stale, *expected]:
            if name in expected and before[name] == expected[name]:
                continue
            if _snapshot(repo_root, name) != before[name]:
                raise ValueError(f"concurrent change: {name}")
            path = repo_root / name
            if name in stale:
                path.unlink()
                written.append(f"(removed) {name}")
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                temp = Path(tmp.name)
            try:
                temp.write_bytes(expected[name])
                if _snapshot(repo_root, name) != before[name]:
                    raise ValueError(f"concurrent change: {name}")
                os.replace(temp, path)
                written.append(name)
            finally:
                temp.unlink(missing_ok=True)
        return len(expected), written, []
    except (ValueError, OSError) as exc:
        return 0, written, [f"[Generate] {exc}. Already changed: {written}"]
