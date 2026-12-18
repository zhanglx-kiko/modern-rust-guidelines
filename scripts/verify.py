#!/usr/bin/env python3
"""Unified repository, rule, diagnostic, semantic, and MSRV verification entrypoint."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.verify_lib import (
    EXPECTED_DEV_TOOLCHAIN,
    EXPECTED_MSRV_TOOLCHAIN,
    validate_verify_cli_flags,
)
from scripts.verify_lib.configs_check import run_configs_consumer_checks
from scripts.verify_lib.diagnostics import DiagnosticVerificationError, run_diagnostic_suite
from scripts.verify_lib.generator import check_generated_artifacts
from scripts.verify_lib.manual import parse_manual_file, verify_markdown_links
from scripts.verify_lib.repo_checks import (
    CORE_MARKDOWN_FILES,
    check_docs_version_and_hygiene,
    check_required_files,
    check_rule_references,
    check_skill,
    check_text_encoding_and_eol,
    check_workspace_and_toolchain_config,
    load_workspace_members,
    verify_cargo_metadata_alignment,
)
from scripts.verify_lib.runner import (
    probe_toolchain,
    run_cmd,
    run_dev_workspace_checks,
    run_ecosystem_checks,
    run_msrv_checks,
    run_python_self_tests,
)


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def _print_rules(repo_root: Path, as_json: bool) -> int:
    parsed = parse_manual_file(repo_root)
    if parsed.errors:
        for err in parsed.errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    level_counts: dict[str, int] = {"【强制】": 0, "【推荐】": 0, "【参考】": 0}
    method_counts: dict[str, int] = {
        "编译诊断": 0,
        "静态检查": 0,
        "运行期测试": 0,
        "文档测试": 0,
        "性能基准": 0,
        "人工评审": 0,
    }
    manual_only_count = 0
    for rule in parsed.rules:
        if rule.level in level_counts:
            level_counts[rule.level] += 1
        for m in rule.verification_methods:
            if m in method_counts:
                method_counts[m] += 1
        if rule.is_manual_only:
            manual_only_count += 1

    if as_json:
        payload = {
            "manual_version": parsed.version,
            "rule_count": len(parsed.rules),
            "level_counts": level_counts,
            "verification_method_counts": method_counts,
            "manual_only_count": manual_only_count,
            "automated_or_hybrid_count": len(parsed.rules) - manual_only_count,
            "verification_method_overlap_note": (
                "A rule may combine multiple verification methods; method counts overlap and "
                "must not be summed directly."
            ),
            "rules": [rule.to_dict() for rule in parsed.rules],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(
        f"Manual version: {parsed.version} ({len(parsed.rules)} formal rules; "
        f"强制={level_counts['【强制】']}, 推荐={level_counts['【推荐】']}, 参考={level_counts['【参考】']}; "
        f"automated/hybrid={len(parsed.rules) - manual_only_count}, manual_only={manual_only_count})"
    )
    for rule in parsed.rules:
        scenes = ", ".join(rule.scenes)
        evidence = ", ".join(rule.evidence)
        methods = ", ".join(rule.verification_methods)
        location = " / ".join(p for p in (rule.part, rule.chapter) if p)
        print(f"- {rule.rule_id} {rule.level} {rule.title}")
        if location:
            print(f"  Location: {location}")
        print(f"  Scenes: {scenes} | Evidence: {evidence} | Methods: {methods} | Scope: {rule.version_scope}")
        if rule.is_manual_only:
            print(f"  ManualReview: {rule.manual_review_requirements}")
        else:
            print(f"  Verification: {', '.join(rule.verification_entries)}")
        print(f"  Boundary: {rule.automation_boundary}")
    return 0


def _run_rules_and_repo_checks(repo_root: Path) -> tuple[list[str], tuple[str, ...]]:
    errors: list[str] = []

    req_errors = check_required_files(repo_root)
    errors.extend(req_errors)
    print(f"[{'PASS' if not req_errors else 'FAIL'}] Required files check ({len(req_errors)} error(s))")

    checked_files, enc_errors = check_text_encoding_and_eol(repo_root)
    errors.extend(enc_errors)
    print(
        f"[{'PASS' if not enc_errors else 'FAIL'}] UTF-8/LF encoding check "
        f"({checked_files} text files, {len(enc_errors)} error(s))"
    )

    manual_res = parse_manual_file(repo_root)
    errors.extend(manual_res.errors)
    print(
        f"[{'PASS' if not manual_res.errors else 'FAIL'}] Manual rules parse & schema check "
        f"(version={manual_res.version}, rules={len(manual_res.rules)}, {len(manual_res.errors)} error(s))"
    )

    members, cfg_errors = check_workspace_and_toolchain_config(repo_root)
    errors.extend(cfg_errors)
    print(
        f"[{'PASS' if not cfg_errors else 'FAIL'}] Workspace, lint inheritance & toolchain config check "
        f"({len(members)} member(s), {len(cfg_errors)} error(s))"
    )

    doc_errors = check_docs_version_and_hygiene(repo_root, manual_res.version)
    errors.extend(doc_errors)
    print(
        f"[{'PASS' if not doc_errors else 'FAIL'}] Version sync & hygiene check "
        f"({len(doc_errors)} error(s))"
    )

    links_checked, link_errors = verify_markdown_links(repo_root, CORE_MARKDOWN_FILES)
    errors.extend(link_errors)
    print(
        f"[{'PASS' if not link_errors else 'FAIL'}] Markdown relative links & anchors check "
        f"({links_checked} links, {len(link_errors)} error(s))"
    )

    skill_count, skill_errors = check_skill(repo_root / "skills/modern-rust-guidelines", manual_res.rules)
    ai = repo_root / "ai/AGENTS.md"
    if ai.is_file():
        skill_errors.extend(check_rule_references(ai.read_text(encoding="utf-8"),
                                                  {r.rule_id for r in manual_res.rules}, "ai/AGENTS.md"))
    errors.extend(skill_errors)
    print(f"[{'FAIL' if skill_errors else 'PASS'}] Standalone Skill and AI ({skill_count} Skill links, "
          f"{len(manual_res.rules)} IDs, {len(skill_errors)} error(s))")
    return errors, members


def _run_diagnostics_phase(repo_root: Path) -> list[str]:
    errors: list[str] = []
    # Guarantee root workspace lint configuration & member inheritance are validated alongside diagnostics.
    _, cfg_errors = check_workspace_and_toolchain_config(repo_root)
    if cfg_errors:
        errors.extend(cfg_errors)
        print(f"[FAIL] Pre-diagnostic workspace lint config check ({len(cfg_errors)} error(s))")
        return errors

    probes = probe_toolchain(repo_root, EXPECTED_DEV_TOOLCHAIN, require_lint_tools=True)
    for res in probes:
        if not res.passed:
            errors.append(f"[Toolchain] {res.label}: {res.summary} ({res.stderr.strip()})")
    if errors:
        print(f"[FAIL] Toolchain {EXPECTED_DEV_TOOLCHAIN} probe failed")
        return errors

    try:
        case_results, _ = run_diagnostic_suite(repo_root, toolchain=EXPECTED_DEV_TOOLCHAIN)
    except DiagnosticVerificationError as exc:
        errors.append(f"[Diagnostics] {exc}")
        print(f"[FAIL] Diagnostic suite aborted: {exc}")
        return errors

    for case in case_results:
        status = "PASS" if case.passed else "FAIL"
        loc = f"{case.target_file}:{case.expected_line}" if case.expected_line else case.target_file
        print(
            f"[{status}] {case.name} ({loc}) expected={case.expected_code} "
            f"actual={list(case.actual_codes)} exit={case.returncode} - {case.details}"
        )
        if not case.passed:
            errors.append(f"[Diagnostics:{case.name}] {case.details}")
    return errors


def _run_dev_workspace_phase(repo_root: Path, expected_members: tuple[str, ...]) -> list[str]:
    errors: list[str] = []
    probes = probe_toolchain(repo_root, EXPECTED_DEV_TOOLCHAIN, require_lint_tools=True)
    for res in probes:
        print(f"[{'PASS' if res.passed else 'FAIL'}] Probe {res.label}: {res.summary}")
        if not res.passed:
            errors.append(f"[Toolchain] {res.label}: {res.summary} ({res.stderr.strip()})")
    if errors:
        return errors

    results, metadata_obj = run_dev_workspace_checks(repo_root, toolchain=EXPECTED_DEV_TOOLCHAIN)
    for res in results:
        print(f"[{'PASS' if res.passed else 'FAIL'}] {res.label}: {res.summary}")
        if not res.passed:
            errors.append(
                f"[Workspace:{res.label}] {res.summary}\nstdout: {res.stdout.strip()}\nstderr: {res.stderr.strip()}"
            )

    if metadata_obj is not None:
        meta_errors = verify_cargo_metadata_alignment(
            metadata_obj,
            expected_members,
            repo_root=repo_root,
        )
        errors.extend(meta_errors)
        print(
            f"[{'PASS' if not meta_errors else 'FAIL'}] Cargo metadata alignment check "
            f"({len(meta_errors)} error(s))"
        )
    return errors


def _run_msrv_phase(repo_root: Path, expected_members: tuple[str, ...]) -> list[str]:
    errors: list[str] = []
    results, metadata_obj = run_msrv_checks(repo_root, msrv_toolchain=EXPECTED_MSRV_TOOLCHAIN)
    for res in results:
        print(f"[{'PASS' if res.passed else 'FAIL'}] {res.label}: {res.summary}")
        if not res.passed:
            errors.append(
                f"[MSRV:{res.label}] {res.summary}\nstdout: {res.stdout.strip()}\nstderr: {res.stderr.strip()}"
            )
    if metadata_obj is not None:
        meta_errors = verify_cargo_metadata_alignment(
            metadata_obj,
            expected_members,
            repo_root=repo_root,
        )
        errors.extend(meta_errors)
        print(
            f"[{'PASS' if not meta_errors else 'FAIL'}] MSRV Cargo metadata alignment check "
            f"({len(meta_errors)} error(s))"
        )
    return errors


def _run_generated_phase(repo_root: Path) -> list[str]:
    checked, gen_errors = check_generated_artifacts(repo_root)
    print(
        f"[{'PASS' if not gen_errors else 'FAIL'}] Generated artifacts zero-drift check "
        f"({checked} files, {len(gen_errors)} error(s))"
    )
    return gen_errors


def _run_configs_phase(repo_root: Path) -> list[str]:
    cases, cfg_errors = run_configs_consumer_checks(repo_root, toolchain=EXPECTED_DEV_TOOLCHAIN)
    for case in cases:
        print(f"[{'PASS' if case.passed else 'FAIL'}] configs/{case.name}: {case.summary}")
    return cfg_errors


def _run_ecosystem_phase(repo_root: Path) -> list[str]:
    errors: list[str] = []
    results = run_ecosystem_checks(
        repo_root,
        dev_toolchain=EXPECTED_DEV_TOOLCHAIN,
        msrv_toolchain=EXPECTED_MSRV_TOOLCHAIN,
    )
    for res in results:
        print(f"[{'PASS' if res.passed else 'FAIL'}] {res.label}: {res.summary}")
        if not res.passed:
            errors.append(
                f"[Ecosystem:{res.label}] {res.summary}\nstdout: {res.stdout.strip()}\nstderr: {res.stderr.strip()}"
            )
    return errors


def _run_site_phase(repo_root: Path) -> list[str]:
    errors: list[str] = []
    npm_exe = shutil.which("npm")
    node_exe = shutil.which("node")
    if not npm_exe or not node_exe:
        msg = "[Site] Node.js and npm are required for '--site' verification"
        print(f"[FAIL] {msg}")
        return [msg]

    if not (repo_root / "site/node_modules").is_dir():
        msg = "[Site] Missing site/node_modules; run 'npm --prefix site ci' before '--site'"
        print(f"[FAIL] {msg}")
        return [msg]

    build_res = run_cmd(
        "vitepress docs:build",
        [npm_exe, "--prefix", "site", "run", "docs:build"],
        repo_root,
        timeout_seconds=300,
    )
    print(f"[{'PASS' if build_res.passed else 'FAIL'}] {build_res.label}: {build_res.summary}")
    if not build_res.passed:
        errors.append(
            f"[Site:build] {build_res.summary}\nstdout: {build_res.stdout.strip()}\nstderr: {build_res.stderr.strip()}"
        )
        return errors

    verify_res = run_cmd(
        "vitepress anchor & search verify",
        [node_exe, "site/scripts/verify-site.mjs"],
        repo_root,
        timeout_seconds=120,
    )
    print(f"[{'PASS' if verify_res.passed else 'FAIL'}] {verify_res.label}: {verify_res.summary}")
    if verify_res.stdout.strip():
        print(f"  {verify_res.stdout.strip()}")
    if not verify_res.passed:
        errors.append(
            f"[Site:verify] {verify_res.summary}\nstdout: {verify_res.stdout.strip()}\nstderr: {verify_res.stderr.strip()}"
        )
    return errors


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Verify Modern Rust Guidelines (Lingxiao Edition) repository consistency, "
        "generated artifacts, reusable configs, examples, diagnostics, verifier tests, MSRV, ecosystem, and docs site.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--list-rules",
        action="store_true",
        help="Parse and list all formal rules from the authoritative Chinese manual.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Format --list-rules output as JSON (must be combined with --list-rules).",
    )
    parser.add_argument(
        "--rules",
        action="store_true",
        help="Run repository files, encoding/LF, manual rules, config sync, and link checks.",
    )
    parser.add_argument(
        "--generated",
        action="store_true",
        help="Run read-only SSOT zero-drift check across all derived artifacts.",
    )
    parser.add_argument(
        "--configs",
        action="store_true",
        help="Validate configs/ templates in isolated consumer Cargo projects (rustfmt + clippy).",
    )
    parser.add_argument(
        "--workspace",
        action="store_true",
        help="Run fixed-toolchain (1.100.1) workspace fmt, check, clippy, test, doc, and CLI checks.",
    )
    parser.add_argument(
        "--diagnostics",
        action="store_true",
        help="Run fixed-toolchain compliant/violation diagnostic fixtures and semantic counterexample.",
    )
    parser.add_argument(
        "--self-tests",
        action="store_true",
        help="Run reliable structured Python verifier self-tests (rejects 0 tests / skipped modules / import failures).",
    )
    parser.add_argument(
        "--msrv",
        action="store_true",
        help="Run real MSRV (1.85.0) workspace check, test, and doctest verification.",
    )
    parser.add_argument(
        "--ecosystem",
        action="store_true",
        help="Run isolated ecosystem workspace (Tokio + Serde) checks on dev (1.100.1) and MSRV (1.85.0).",
    )
    parser.add_argument(
        "--site",
        action="store_true",
        help="Build VitePress docs site and verify internal links, rule anchors and local MiniSearch queries.",
    )
    raw_argv = list(sys.argv[1:]) if argv is None else list(argv)
    args = parser.parse_args(raw_argv)

    # Single source of truth shared with manual.py: rejects duplicate flags,
    # --json without --list-rules, and --list-rules combined with phase flags.
    flag_errors = validate_verify_cli_flags(raw_argv)
    if flag_errors:
        parser.error("; ".join(flag_errors))

    selective = (
        args.rules
        or args.generated
        or args.configs
        or args.workspace
        or args.diagnostics
        or args.self_tests
        or args.msrv
        or args.ecosystem
        or args.site
    )

    if args.list_rules:
        return _print_rules(REPO_ROOT, as_json=args.json)
    all_errors: list[str] = []
    members: tuple[str, ...] = ()

    if not selective or args.rules:
        rules_errors, members = _run_rules_and_repo_checks(REPO_ROOT)
        all_errors.extend(rules_errors)
    elif args.workspace or args.msrv:
        # Resolve expected workspace members directly from root Cargo.toml so standalone
        # `--workspace` or `--msrv` never depends on `--rules` running first.
        members, member_errors = load_workspace_members(REPO_ROOT)
        all_errors.extend(member_errors)
        if member_errors:
            print(
                f"[FAIL] Workspace members resolution check ({len(member_errors)} error(s))"
            )

    if not selective or args.generated or args.rules:
        all_errors.extend(_run_generated_phase(REPO_ROOT))

    if not selective or args.configs:
        all_errors.extend(_run_configs_phase(REPO_ROOT))

    if not selective or args.workspace:
        all_errors.extend(_run_dev_workspace_phase(REPO_ROOT, members))

    if not selective or args.diagnostics:
        all_errors.extend(_run_diagnostics_phase(REPO_ROOT))

    if not selective or args.self_tests:
        self_test_res = run_python_self_tests(REPO_ROOT)
        print(
            f"[{'PASS' if self_test_res.passed else 'FAIL'}] python verifier self-tests: "
            f"{self_test_res.summary}"
        )
        if not self_test_res.passed:
            details = self_test_res.output.strip()
            all_errors.append(
                f"[SelfTests] {self_test_res.summary}"
                + (f"\n{details}" if details else "")
            )

    if not selective or args.msrv:
        all_errors.extend(_run_msrv_phase(REPO_ROOT, members))

    if args.ecosystem:
        all_errors.extend(_run_ecosystem_phase(REPO_ROOT))

    if args.site:
        all_errors.extend(_run_site_phase(REPO_ROOT))

    if all_errors:
        print(f"\nVerification FAILED with {len(all_errors)} error(s):", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("\nAll selected verification checks PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
