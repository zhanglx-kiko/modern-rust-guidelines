"""Unit tests for manual parser, verification command & capability checks, license integrity, and encoding."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import verify as verify_cli
from scripts.verify_lib import (
    EXPECTED_RULE_LEVELS,
    MANUAL_FILENAME,
    REQUIRED_RULE_IDS,
    REQUIRED_RUST_TEST_TARGETS,
    REQUIRED_WORKSPACE_MEMBERS,
    scheduled_required_rust_test_runs,
)
from scripts.verify_lib.manual import (
    APPENDIX_END_MARKER,
    APPENDIX_START_MARKER,
    _phase_capabilities,
    _scheduled_workspace_rust_test_capabilities,
    _validate_verification_entry,
    parse_manual_file,
    parse_manual_text,
    render_appendix_mapping_table,
)
from scripts.verify_lib.repo_checks import (
    check_docs_version_and_hygiene,
    check_license_file,
    check_text_encoding_and_eol,
    check_workspace_and_toolchain_config,
    verify_cargo_metadata_alignment,
)


VALID_RULE_TEMPLATE = """# 现代 Rust 开发手册（凌霄版）

- **手册版本**：`0.1.0-dev`

正文引用 `RS-ERR-001` 与表格中的 `RS-ERR-001` 不应被计为重复定义。

```markdown
### RS-ERR-001：代码围栏内的示意标题不应被解析
- **规则 ID**：`RS-ERR-001`
```

~~~markdown
### RS-FAKE-999：波浪线围栏内的示意标题也不应被解析
~~~

### RS-ERR-001：测试正式规则

- **规则 ID**：`RS-ERR-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`python -B scripts/verify.py`
- **自动化覆盖**：覆盖业务测试与契约验证。
- **自动化边界**：这里清楚描述自动化覆盖边界与人工评审边界。

#### 要求
保留失败语义。

#### 理由
防止静默覆写状态。

#### 正例
```rust
fn ok() {}
```

#### 反例
```rust
fn bad() {}
```

#### 例外与边界
契约明确约定时另行说明。

#### 参考资料
- [Rust Book](https://doc.rust-lang.org/book/)

## 附录：可执行规则字典与自动化门禁映射

<!-- GENERATED:RULE_MAPPING_TABLE:START -->
| 规则 ID | 约束等级 | 验证方式 | 已接入的实际验证入口 / 人工检查焦点 | 自动化真实覆盖范围 | 必须由人工评审或补充测试把关的边界 |
| --- | --- | --- | --- | --- | --- |
| `RS-ERR-001` | 【强制】 | `运行期测试`、`人工评审` | `python -B scripts/verify.py` | 覆盖业务测试与契约验证。 | 这里清楚描述自动化覆盖边界与人工评审边界。 |
<!-- GENERATED:RULE_MAPPING_TABLE:END -->
"""


def _mutate_manual_rule_entries(
    manual_text: str,
    rule_id: str,
    *,
    body_entries: str | None = None,
    table_entries: str | None = None,
) -> str:
    """In-memory mutation helper targeting one rule's body metadata and/or Appendix mapping row."""

    mutated = manual_text
    if body_entries is not None:
        pattern = re.compile(
            rf"(### {re.escape(rule_id)}：.+?\n(?:.*?\n)*?- \*\*验证入口\*\*：)(.+?)(\n)",
        )
        new_text, count = pattern.subn(rf"\g<1>{body_entries}\g<3>", mutated, count=1)
        if count != 1:
            raise AssertionError(f"Expected exactly 1 body entry match for {rule_id}, got {count}")
        mutated = new_text

    if table_entries is not None:
        # 6-column Appendix mapping row: | `ID` | level | methods | entries | auto | manual |
        row_pattern = re.compile(
            rf"^(\|\s*`{re.escape(rule_id)}`\s*\|\s*[^|]+\|\s*[^|]+\|\s*)([^|]+?)(\s*\|.*)$",
            re.MULTILINE,
        )
        new_text, count = row_pattern.subn(rf"\g<1>{table_entries}\g<3>", mutated, count=1)
        if count != 1:
            raise AssertionError(f"Expected exactly 1 mapping table row for {rule_id}, got {count}")
        mutated = new_text

    return mutated


class TestManualParser(unittest.TestCase):
    def test_ignores_fenced_code_blocks_and_inline_rule_references(self) -> None:
        result = parse_manual_text(
            VALID_RULE_TEMPLATE,
            repo_root=None,
            required_rule_ids=("RS-ERR-001",),
        )
        self.assertEqual(result.errors, ())
        self.assertEqual(result.version, "0.1.0-dev")
        self.assertEqual(len(result.rules), 1)
        rule = result.rules[0]
        self.assertEqual(rule.rule_id, "RS-ERR-001")
        self.assertEqual(rule.level, "【强制】")
        self.assertEqual(rule.scenes, ("APP", "LIB"))
        self.assertEqual(rule.evidence, ("OFFICIAL", "LINGXIAO"))
        self.assertIsNotNone(rule.version_scope_parsed)
        assert rule.version_scope_parsed is not None
        self.assertEqual(rule.version_scope_parsed.edition, "2024")
        self.assertEqual(rule.version_scope_parsed.msrv, "1.85.0")
        self.assertEqual(rule.version_scope_parsed.toolchain, "1.100.1")

    def test_rejects_duplicate_rule_id_and_malformed_heading(self) -> None:
        duplicate_text = (
            VALID_RULE_TEMPLATE.replace(
                "## 附录：可执行规则字典与自动化门禁映射",
                "### RS-ERR-001：重复编号规则\n- **规则 ID**：`RS-ERR-001`\n\n## 附录：可执行规则字典与自动化门禁映射",
            )
        )
        res_dup = parse_manual_text(duplicate_text, repo_root=None, required_rule_ids=("RS-ERR-001",))
        self.assertTrue(any("Duplicate rule ID 'RS-ERR-001'" in e for e in res_dup.errors))

        malformed = VALID_RULE_TEMPLATE.replace("### RS-ERR-001：测试正式规则", "### RS-ERR-1：位数不足")
        res_mal = parse_manual_text(malformed, repo_root=None, required_rule_ids=())
        self.assertTrue(any("Malformed rule heading" in e for e in res_mal.errors))

    def test_rejects_missing_metadata_subsection_and_id_mismatch(self) -> None:
        missing_meta = VALID_RULE_TEMPLATE.replace(
            "- **自动化边界**：这里清楚描述自动化覆盖边界与人工评审边界。\n", ""
        )
        res_meta = parse_manual_text(missing_meta, repo_root=None, required_rule_ids=("RS-ERR-001",))
        self.assertTrue(any("missing metadata fields: 自动化边界" in e for e in res_meta.errors))

        missing_sec = VALID_RULE_TEMPLATE.replace("#### 例外与边界\n契约明确约定时另行说明。\n", "")
        res_sec = parse_manual_text(missing_sec, repo_root=None, required_rule_ids=("RS-ERR-001",))
        self.assertTrue(any("missing subsections: 例外与边界" in e for e in res_sec.errors))

        mismatch = VALID_RULE_TEMPLATE.replace("- **规则 ID**：`RS-ERR-001`", "- **规则 ID**：`RS-ERR-002`")
        res_mis = parse_manual_text(mismatch, repo_root=None, required_rule_ids=("RS-ERR-001",))
        self.assertTrue(any("must be strictly '`RS-ERR-001`'" in e for e in res_mis.errors))

    def test_rejects_unquoted_stray_tokens_in_scenes_and_evidence(self) -> None:
        # Reproduces Codex R1-04 #2 and #3: unquoted UNSUPPORTED / UNKNOWN mixed with valid tokens.
        bad = (
            VALID_RULE_TEMPLATE.replace("`APP`、`LIB`", "`APP`、UNSUPPORTED、`LIB`")
            .replace("`OFFICIAL`、`LINGXIAO`", "`OFFICIAL`、UNKNOWN、`LINGXIAO`")
        )
        result = parse_manual_text(bad, repo_root=None, required_rule_ids=("RS-ERR-001",))
        self.assertTrue(any("UNSUPPORTED" in e for e in result.errors), result.errors)
        self.assertTrue(any("UNKNOWN" in e for e in result.errors), result.errors)

    def test_rejects_invalid_version_scope_values_and_baseline_drift(self) -> None:
        # Reproduces Codex R1-04 #1: Edition 2099 / MSRV 9.99.0 / Toolchain nope.
        bad_scope = VALID_RULE_TEMPLATE.replace(
            "`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`",
            "`Edition 2099` / `MSRV 9.99.0` / `Toolchain nope`",
        )
        result = parse_manual_text(bad_scope, repo_root=None, required_rule_ids=("RS-ERR-001",))
        self.assertTrue(any("unsupported Rust Edition '2099'" in e for e in result.errors), result.errors)
        self.assertTrue(any("invalid Toolchain segment" in e for e in result.errors), result.errors)

        drifted = VALID_RULE_TEMPLATE.replace(
            "`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`",
            "`Edition 2021` / `MSRV 1.88.0` / `Toolchain 1.99.1`",
        )
        res_drift = parse_manual_text(drifted, repo_root=None, required_rule_ids=("RS-ERR-001",))
        self.assertTrue(any("Edition '2021' conflicts" in e for e in res_drift.errors), res_drift.errors)
        self.assertTrue(any("MSRV '1.88.0' conflicts" in e for e in res_drift.errors), res_drift.errors)
        self.assertTrue(any("Toolchain '1.99.1' conflicts" in e for e in res_drift.errors), res_drift.errors)

    def test_rejects_invalid_cargo_and_python_verification_commands(self) -> None:
        invalid_commands = (
            ("cargo_ghost_flag", "cargo +1.100.1 test --ghost", "--ghost"),
            ("cargo_doc_and_no_run", "cargo +1.100.1 test --workspace --doc --no-run", "--no-run"),
            ("cargo_doc_and_all_targets", "cargo +1.100.1 test --workspace --doc --all-targets", "multiple target"),
            ("cargo_workspace_and_pkg", "cargo +1.100.1 test --workspace -p retry-config", "cannot combine"),
            ("cargo_incomplete_no_subcmd", "cargo +1.100.1", "incomplete"),
            ("cargo_incomplete_test", "cargo +1.100.1 test", "incomplete"),
            ("cargo_missing_pkg_value", "cargo +1.100.1 test -p", "missing package name"),
            ("cargo_check_no_scope", "cargo +1.100.1 check --locked", "must specify"),
            ("cargo_unknown_pkg", "cargo +1.100.1 test -p ghost-pkg", "unknown workspace package"),
            ("cargo_unknown_test_target", "cargo +1.100.1 test -p retry-config --test ghost", "unknown integration test"),
            ("cargo_test_target_wrong_pkg_a", "cargo +1.100.1 test -p label-catalog --test contract --locked", "unknown integration test"),
            ("cargo_test_target_wrong_pkg_b", "cargo +1.100.1 test -p retry-config --test ownership --locked", "unknown integration test"),
            ("cargo_test_target_wrong_pkg_c", "cargo +1.100.1 test -p quota-ledger --test contract --locked", "unknown integration test"),
            ("cargo_test_target_without_pkg", "cargo +1.100.1 test --workspace --test ownership --locked", "must specify '-p <pkg>'"),
            ("cargo_test_target_without_pkg_num", "cargo +1.100.1 test --workspace --test numeric-overflow --locked", "must specify '-p <pkg>'"),
            ("cargo_run_lib_only_pkg", "cargo +1.100.1 run --locked -p label-catalog", "no binary target"),
            ("cargo_run_lib_only_quota", "cargo +1.100.1 run --locked -p quota-ledger", "no binary target"),
            ("cargo_fmt_without_check", "cargo +1.100.1 fmt --all", "unsupported cargo fmt"),
            ("cargo_clippy_injected_lint", "cargo +1.100.1 clippy --workspace -- -D clippy::unwrap_used", "pass-through"),
            ("cargo_msrv_clippy", "cargo +1.85.0 clippy --workspace --all-targets --locked", "requires dev toolchain"),
            ("cargo_duplicate_flag", "cargo +1.100.1 test --workspace --locked --locked", "duplicate flag"),
            ("python_missing_script", "python -B scripts/missing.py --ghost", "unsupported or unknown Python"),
            ("python_unknown_flag", "python -B scripts/verify.py --ghost", "unknown scripts/verify.py flag"),
            ("python_abbrev_flag", "python -B scripts/verify.py --work", "unknown scripts/verify.py flag"),
            ("python_list_and_workspace", "python -B scripts/verify.py --list-rules --workspace", "cannot be combined"),
            ("python_list_only_as_gate", "python -B scripts/verify.py --list-rules", "not a runnable verification gate"),
            ("python_json_without_list", "python -B scripts/verify.py --json", "only be used together with '--list-rules'"),
        )
        for label, cmd, expected_substr in invalid_commands:
            with self.subTest(case=label, cmd=cmd):
                _, caps, errs = _validate_verification_entry(cmd, REPO_ROOT)
                self.assertEqual(caps, frozenset(), f"{cmd} must not grant verification capabilities")
                self.assertTrue(
                    any(expected_substr in e for e in errs),
                    f"Expected substring {expected_substr!r} in errors for {cmd!r}, got: {errs}",
                )

    def test_verify_cli_and_manual_parser_reject_duplicate_and_invalid_flags_consistently(self) -> None:
        bad_argvs = (
            ("dup_rules", ["--rules", "--rules"], "duplicate flag"),
            ("dup_workspace", ["--workspace", "--workspace"], "duplicate flag"),
            ("dup_diagnostics", ["--diagnostics", "--diagnostics"], "duplicate flag"),
            ("dup_self_tests", ["--self-tests", "--self-tests"], "duplicate flag"),
            ("dup_msrv", ["--msrv", "--msrv"], "duplicate flag"),
            ("dup_list_rules", ["--list-rules", "--list-rules"], "duplicate flag"),
            ("dup_list_rules_with_json", ["--list-rules", "--list-rules", "--json"], "duplicate flag"),
            ("dup_json", ["--list-rules", "--json", "--json"], "duplicate flag"),
            ("list_and_workspace", ["--list-rules", "--workspace"], "cannot be combined"),
            ("list_and_rules", ["--list-rules", "--rules"], "cannot be combined"),
            ("list_and_diagnostics", ["--list-rules", "--diagnostics"], "cannot be combined"),
            ("list_and_self_tests", ["--list-rules", "--self-tests"], "cannot be combined"),
            ("list_and_msrv", ["--list-rules", "--msrv"], "cannot be combined"),
            ("json_without_list", ["--json"], "--list-rules"),
            ("abbreviated_rules", ["--rul"], "unrecognized arguments"),
            ("abbreviated_workspace", ["--work"], "unrecognized arguments"),
        )
        for label, argv, expected_msg in bad_argvs:
            with self.subTest(case=label, argv=argv):
                # 1. Real CLI rejects with exit code 2
                err_buf = io.StringIO()
                with contextlib.redirect_stderr(err_buf):
                    with self.assertRaises(SystemExit) as ctx:
                        verify_cli.main(argv)
                self.assertEqual(ctx.exception.code, 2)
                self.assertIn(expected_msg, err_buf.getvalue())

                # 2. Manual static parser rejects the exact same command consistently
                cmd = "python -B scripts/verify.py " + " ".join(argv)
                _, caps, errs = _validate_verification_entry(cmd, REPO_ROOT)
                self.assertEqual(caps, frozenset(), f"{cmd} must not grant verification capabilities")
                self.assertTrue(len(errs) >= 1, f"Manual parser must also reject {cmd!r}")

        # Valid --help exits 0 cleanly
        out_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf):
            with self.assertRaises(SystemExit) as help_ctx:
                verify_cli.main(["--help"])
        self.assertEqual(help_ctx.exception.code, 0)
        self.assertIn("--list-rules", out_buf.getvalue())

        # Valid --list-rules and --list-rules --json still exit 0
        for valid_argv in (["--list-rules"], ["--list-rules", "--json"]):
            with self.subTest(valid_cli=valid_argv):
                out_buf = io.StringIO()
                with contextlib.redirect_stdout(out_buf):
                    rc = verify_cli.main(valid_argv)
                self.assertEqual(rc, 0)
                self.assertIn("RS-OWN-001", out_buf.getvalue())

    def test_manual_rejects_cargo_test_target_when_autotests_disabled_without_explicit_target(self) -> None:
        real_text = (REPO_ROOT / MANUAL_FILENAME).read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            temp_repo = Path(tmp) / "repo"
            temp_repo.mkdir()
            for fname in ("Cargo.toml", "rust-toolchain.toml", "rustfmt.toml", "LICENSE"):
                shutil.copy2(REPO_ROOT / fname, temp_repo / fname)
            for member in REQUIRED_WORKSPACE_MEMBERS:
                shutil.copytree(REPO_ROOT / member, temp_repo / member)
            shutil.copytree(REPO_ROOT / "fixtures", temp_repo / "fixtures")
            shutil.copytree(REPO_ROOT / "scripts", temp_repo / "scripts", ignore=shutil.ignore_patterns("__pycache__"))

            pkg_toml = temp_repo / "examples/retry-config/Cargo.toml"
            pkg_toml.write_text(
                pkg_toml.read_text(encoding="utf-8").replace(
                    "publish = false\n", "publish = false\nautotests = false\n"
                ),
                encoding="utf-8",
                newline="\n",
            )

            entry = "`examples/retry-config/src/lib.rs`、`examples/retry-config/tests/contract.rs`、`cargo +1.100.1 test -p retry-config --test contract --locked`"
            mutated = _mutate_manual_rule_entries(
                real_text, "RS-API-001", body_entries=entry, table_entries=entry
            )
            res = parse_manual_text(mutated, repo_root=temp_repo)
            self.assertTrue(
                any("autotests = false" in e and "contract" in e for e in res.errors),
                res.errors,
            )

    def test_rs_api_001_verification_capability_matrix(self) -> None:
        real_text = (REPO_ROOT / MANUAL_FILENAME).read_text(encoding="utf-8")

        rejected_commands = (
            ("cargo_fmt", "cargo +1.100.1 fmt --all -- --check", "rust_contract_tests"),
            ("cargo_check", "cargo +1.100.1 check --workspace --all-targets --locked", "rust_contract_tests"),
            ("cargo_test_no_run", "cargo +1.100.1 test --workspace --locked --no-run", "rust_contract_tests"),
            ("cargo_test_doc", "cargo +1.100.1 test --workspace --doc --locked", "rust_contract_tests"),
            ("cargo_doc", "cargo +1.100.1 doc --workspace --no-deps --locked", "rust_contract_tests"),
            ("cargo_test_ghost", "cargo +1.100.1 test --ghost", "--ghost"),
            ("cargo_test_other_pkg_all", "cargo +1.100.1 test -p label-catalog --all-targets --locked", "rust_contract_tests"),
            ("cargo_test_other_pkg_target", "cargo +1.100.1 test -p label-catalog --test ownership --locked", "rust_contract_tests"),
            ("verify_rules_only", "python -B scripts/verify.py --rules", "rust_contract_tests"),
            ("verify_list_workspace", "python -B scripts/verify.py --list-rules --workspace", "--list-rules"),
        )
        for label, cmd, expected_hint in rejected_commands:
            with self.subTest(rejected=label, cmd=cmd):
                entry = f"`examples/retry-config/src/lib.rs`、`examples/retry-config/tests/contract.rs`、`{cmd}`"
                mutated = _mutate_manual_rule_entries(
                    real_text, "RS-API-001", body_entries=entry, table_entries=entry
                )
                res = parse_manual_text(mutated, repo_root=REPO_ROOT)
                self.assertTrue(
                    any("RS-API-001" in e and expected_hint in e for e in res.errors),
                    f"Expected RS-API-001 rejection containing {expected_hint!r} for {cmd!r}, got: {res.errors}",
                )

        accepted_commands = (
            ("verify_workspace", "python -B scripts/verify.py --workspace"),
            ("verify_full", "python -B scripts/verify.py"),
            ("cargo_test_all_targets", "cargo +1.100.1 test --workspace --all-targets --locked"),
            ("cargo_test_contract", "cargo +1.100.1 test --locked -p retry-config --test contract"),
        )
        for label, cmd in accepted_commands:
            with self.subTest(accepted=label, cmd=cmd):
                entry = f"`examples/retry-config/src/lib.rs`、`examples/retry-config/tests/contract.rs`、`{cmd}`"
                mutated = _mutate_manual_rule_entries(
                    real_text, "RS-API-001", body_entries=entry, table_entries=entry
                )
                res = parse_manual_text(mutated, repo_root=REPO_ROOT)
                self.assertEqual(res.errors, (), f"Expected {cmd!r} to be accepted for RS-API-001")

    def test_all_registered_rules_body_table_and_joint_capability_contracts(self) -> None:
        real_text = (REPO_ROOT / MANUAL_FILENAME).read_text(encoding="utf-8")

        # 1. Table-only downgrade, body-only downgrade, wrong-package substitution, --no-run,
        # and simultaneous both-sides downgrade must all fail.
        failure_cases = (
            ("err001_table_rules_only", "RS-ERR-001", None, "`python -B scripts/verify.py --rules`", "semantic_counterexample"),
            ("agt001_table_rules_only", "RS-AGT-001", None, "`python -B scripts/verify.py --rules`", "verifier_self_tests"),
            ("own001_both_rules_only", "RS-OWN-001", "`python -B scripts/verify.py --rules`", "`python -B scripts/verify.py --rules`", "ownership_move_diagnostics"),
            ("own002_unrelated_pkg_test", "RS-OWN-002", "`cargo +1.100.1 test -p retry-config --test contract --locked`", "`cargo +1.100.1 test -p retry-config --test contract --locked`", "ownership_borrow_conflict_diagnostics"),
            ("own003_no_run_only", "RS-OWN-003", "`cargo +1.100.1 test -p label-catalog --locked --no-run`", "`cargo +1.100.1 test -p label-catalog --locked --no-run`", "ownership_local_ref_diagnostics"),
            ("own004_diagnostics_without_ownership_tests", "RS-OWN-004", "`python -B scripts/verify.py --diagnostics`", "`python -B scripts/verify.py --diagnostics`", "rust_ownership_tests"),
            ("own004_tests_without_lifetime_diagnostics", "RS-OWN-004", "`cargo +1.100.1 test --locked -p label-catalog --test ownership`", "`cargo +1.100.1 test --locked -p label-catalog --test ownership`", "ownership_lifetime_diagnostics"),
            ("own005_unrelated_retry_contract", "RS-OWN-005", "`cargo +1.100.1 test --locked -p retry-config --test contract`", "`cargo +1.100.1 test --locked -p retry-config --test contract`", "rust_ownership_tests"),
            ("own005_retry_all_targets", "RS-OWN-005", "`cargo +1.100.1 test -p retry-config --all-targets --locked`", "`cargo +1.100.1 test -p retry-config --all-targets --locked`", "rust_ownership_tests"),
            ("own005_label_no_run", "RS-OWN-005", "`cargo +1.100.1 test -p label-catalog --locked --no-run`", "`cargo +1.100.1 test -p label-catalog --locked --no-run`", "rust_ownership_tests"),
            ("own005_label_lib_only", "RS-OWN-005", "`cargo +1.100.1 test -p label-catalog --lib --locked`", "`cargo +1.100.1 test -p label-catalog --lib --locked`", "rust_ownership_tests"),
            ("own005_doc_build_only", "RS-OWN-005", "`cargo +1.100.1 doc -p label-catalog --no-deps --locked`", "`cargo +1.100.1 doc -p label-catalog --no-deps --locked`", "rust_ownership_tests"),
            ("num001_cross_target_overflow", "RS-NUM-001", "`cargo +1.100.1 test --locked -p quota-ledger --test numeric-overflow`", "`cargo +1.100.1 test --locked -p quota-ledger --test numeric-overflow`", "rust_numeric_conversion_debug_tests"),
            ("num001_missing_release", "RS-NUM-001", "`cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion`", "`cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion`", "rust_numeric_conversion_release_tests"),
            ("num001_missing_debug_release_target", "RS-NUM-001", "`cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-conversion`", "`cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-conversion`", "rust_numeric_conversion_debug_tests"),
            ("num001_missing_debug_release_all_targets", "RS-NUM-001", "`cargo +1.100.1 test -p quota-ledger --all-targets --release --locked`", "`cargo +1.100.1 test -p quota-ledger --all-targets --release --locked`", "rust_numeric_conversion_debug_tests"),
            ("num001_release_no_run", "RS-NUM-001", "`cargo +1.100.1 test -p quota-ledger --release --locked --no-run`", "`cargo +1.100.1 test -p quota-ledger --release --locked --no-run`", "rust_numeric_conversion_debug_tests"),
            ("num001_unrelated_pkg", "RS-NUM-001", "`cargo +1.100.1 test --locked -p retry-config --test contract`", "`cargo +1.100.1 test --locked -p retry-config --test contract`", "rust_numeric_conversion_debug_tests"),
            ("num001_no_run", "RS-NUM-001", "`cargo +1.100.1 test -p quota-ledger --locked --no-run`", "`cargo +1.100.1 test -p quota-ledger --locked --no-run`", "rust_numeric_conversion_debug_tests"),
            ("num001_doc_build", "RS-NUM-001", "`cargo +1.100.1 doc -p quota-ledger --no-deps --locked`", "`cargo +1.100.1 doc -p quota-ledger --no-deps --locked`", "rust_numeric_conversion_debug_tests"),
            ("num002_cross_target_conversion", "RS-NUM-002", "`cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-conversion`", "`cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-conversion`", "rust_numeric_overflow_debug_tests"),
            ("num002_missing_release", "RS-NUM-002", "`cargo +1.100.1 test --locked -p quota-ledger --test numeric-overflow`", "`cargo +1.100.1 test --locked -p quota-ledger --test numeric-overflow`", "rust_numeric_overflow_release_tests"),
            ("num002_missing_debug_release_target", "RS-NUM-002", "`cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-overflow`", "`cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-overflow`", "rust_numeric_overflow_debug_tests"),
            ("num002_missing_debug_release_all_targets", "RS-NUM-002", "`cargo +1.100.1 test -p quota-ledger --all-targets --release --locked`", "`cargo +1.100.1 test -p quota-ledger --all-targets --release --locked`", "rust_numeric_overflow_debug_tests"),
            ("num002_release_no_run", "RS-NUM-002", "`cargo +1.100.1 test -p quota-ledger --release --locked --no-run`", "`cargo +1.100.1 test -p quota-ledger --release --locked --no-run`", "rust_numeric_overflow_debug_tests"),
            ("num002_lib_only", "RS-NUM-002", "`cargo +1.100.1 test -p quota-ledger --lib --locked`", "`cargo +1.100.1 test -p quota-ledger --lib --locked`", "rust_numeric_overflow_debug_tests"),
            ("err002_both_rules_only", "RS-ERR-002", "`python -B scripts/verify.py --rules`", "`python -B scripts/verify.py --rules`", "clippy_diagnostics"),
            ("api001_table_list_workspace", "RS-API-001", None, "`python -B scripts/verify.py --list-rules --workspace`", "--list-rules"),
            ("own001_body_wrong_table_ok", "RS-OWN-001", "`python -B scripts/verify.py --workspace`", None, "ownership_move_diagnostics"),
            ("err002_body_ok_table_wrong", "RS-ERR-002", None, "`python -B scripts/verify.py --workspace`", "clippy_diagnostics"),
            ("agt001_both_diagnostics_only", "RS-AGT-001", "`python -B scripts/verify.py --diagnostics`", "`python -B scripts/verify.py --diagnostics`", "verifier_self_tests"),
        )
        for label, rid, body_e, table_e, expected_missing in failure_cases:
            with self.subTest(case=label):
                mutated = _mutate_manual_rule_entries(
                    real_text, rid, body_entries=body_e, table_entries=table_e
                )
                res = parse_manual_text(mutated, repo_root=REPO_ROOT)
                self.assertTrue(
                    any(rid in e and expected_missing in e for e in res.errors),
                    f"Expected error mentioning {rid} and {expected_missing!r}, got: {res.errors}",
                )

        # 2. Multiple valid entries jointly satisfying minimum capabilities must be accepted
        # when formal rule body and generated Appendix stay strictly aligned; divergent body vs table fails!
        joint_err001_entries = (
            "`cargo +1.100.1 test --workspace --all-targets --locked`、`python -B scripts/verify.py --diagnostics`"
        )
        joint_err001 = _mutate_manual_rule_entries(
            real_text,
            "RS-ERR-001",
            body_entries=joint_err001_entries,
            table_entries=joint_err001_entries,
        )
        self.assertEqual(parse_manual_text(joint_err001, repo_root=REPO_ROOT).errors, ())

        divergent_err001 = _mutate_manual_rule_entries(
            real_text,
            "RS-ERR-001",
            body_entries=joint_err001_entries,
            table_entries="`python -B scripts/verify.py --workspace`、`python -B scripts/verify.py --diagnostics`",
        )
        res_div = parse_manual_text(divergent_err001, repo_root=REPO_ROOT)
        self.assertTrue(
            any("do not exactly match formal rule capabilities" in e for e in res_div.errors),
            res_div.errors,
        )

        joint_agt001 = _mutate_manual_rule_entries(
            real_text,
            "RS-AGT-001",
            body_entries="`python -B scripts/verify.py --diagnostics`、`python -B scripts/verify.py --self-tests`",
            table_entries="`python -B scripts/verify.py --diagnostics`、`python -B scripts/verify.py --self-tests`",
        )
        self.assertEqual(parse_manual_text(joint_agt001, repo_root=REPO_ROOT).errors, ())

        joint_own004_entries = (
            "`cargo +1.100.1 test -p label-catalog --all-targets --locked`、`python -B scripts/verify.py --diagnostics`"
        )
        joint_own004 = _mutate_manual_rule_entries(
            real_text,
            "RS-OWN-004",
            body_entries=joint_own004_entries,
            table_entries=joint_own004_entries,
        )
        self.assertEqual(parse_manual_text(joint_own004, repo_root=REPO_ROOT).errors, ())

        joint_num_entries = (
            "`cargo +1.100.1 test -p quota-ledger --all-targets --locked`、"
            "`cargo +1.100.1 test -p quota-ledger --all-targets --release --locked`、"
            "`cargo +1.100.1 test --locked -p quota-ledger --doc`"
        )
        joint_num001 = _mutate_manual_rule_entries(
            real_text,
            "RS-NUM-001",
            body_entries=joint_num_entries,
            table_entries=joint_num_entries,
        )
        self.assertEqual(parse_manual_text(joint_num001, repo_root=REPO_ROOT).errors, ())

        joint_num002 = _mutate_manual_rule_entries(
            real_text,
            "RS-NUM-002",
            body_entries=joint_num_entries,
            table_entries=joint_num_entries,
        )
        self.assertEqual(parse_manual_text(joint_num002, repo_root=REPO_ROOT).errors, ())

        # 3. Deleting a backing ownership fixture on disk must revoke that capability even when
        # `--diagnostics` is specified, preventing false claims of automated coverage.
        with tempfile.TemporaryDirectory() as tmp:
            temp_repo = Path(tmp) / "repo"
            temp_repo.mkdir()
            for fname in ("Cargo.toml", "rust-toolchain.toml", "rustfmt.toml", "LICENSE"):
                shutil.copy2(REPO_ROOT / fname, temp_repo / fname)
            for member in REQUIRED_WORKSPACE_MEMBERS:
                shutil.copytree(REPO_ROOT / member, temp_repo / member)
            shutil.copytree(REPO_ROOT / "fixtures", temp_repo / "fixtures")
            shutil.copytree(REPO_ROOT / "scripts", temp_repo / "scripts", ignore=shutil.ignore_patterns("__pycache__"))

            shutil.rmtree(temp_repo / "fixtures/ownership/err_conflicting_borrow")
            res_del = parse_manual_text(real_text, repo_root=temp_repo)
            self.assertTrue(
                any("RS-OWN-002" in e and "ownership_borrow_conflict_diagnostics" in e for e in res_del.errors),
                res_del.errors,
            )

    def test_numeric_rules_strictly_separate_debug_and_release_capabilities(self) -> None:
        real_text = (REPO_ROOT / MANUAL_FILENAME).read_text(encoding="utf-8")

        # 1. Direct command capability checks: no single cargo test invocation may claim BOTH debug and release.
        exact_cap_cases = (
            (
                "cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion",
                frozenset({"rust_numeric_conversion_debug_tests"}),
            ),
            (
                "cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-conversion",
                frozenset({"rust_numeric_conversion_release_tests"}),
            ),
            (
                "cargo +1.100.1 test --locked -p quota-ledger --test numeric-overflow",
                frozenset({"rust_numeric_overflow_debug_tests"}),
            ),
            (
                "cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-overflow",
                frozenset({"rust_numeric_overflow_release_tests"}),
            ),
            (
                "cargo +1.100.1 test -p quota-ledger --all-targets --locked",
                frozenset(
                    {
                        "rust_unit_tests:quota-ledger",
                        "rust_numeric_conversion_debug_tests",
                        "rust_numeric_overflow_debug_tests",
                    }
                ),
            ),
            (
                "cargo +1.100.1 test -p quota-ledger --all-targets --release --locked",
                frozenset(
                    {
                        "rust_unit_tests_release:quota-ledger",
                        "rust_numeric_conversion_release_tests",
                        "rust_numeric_overflow_release_tests",
                    }
                ),
            ),
        )
        for cmd, expected_caps in exact_cap_cases:
            with self.subTest(cmd=cmd):
                _, caps, errs = _validate_verification_entry(cmd, REPO_ROOT)
                self.assertEqual(errs, [], f"Unexpected errors for {cmd!r}: {errs}")
                self.assertEqual(caps, expected_caps)

        # Workspace-wide `--release --all-targets` must NEVER grant default debug capabilities.
        _, ws_rel_caps, ws_rel_errs = _validate_verification_entry(
            "cargo +1.100.1 test --workspace --all-targets --release --locked", REPO_ROOT
        )
        self.assertEqual(ws_rel_errs, [])
        self.assertIn("rust_numeric_conversion_release_tests", ws_rel_caps)
        self.assertIn("rust_numeric_overflow_release_tests", ws_rel_caps)
        self.assertNotIn("rust_numeric_conversion_debug_tests", ws_rel_caps)
        self.assertNotIn("rust_numeric_overflow_debug_tests", ws_rel_caps)

        # 2. Full manual parser contract matrix for BOTH RS-NUM-001 and RS-NUM-002.
        rule_specs = (
            (
                "RS-NUM-001",
                "examples/quota-ledger/tests/numeric-conversion.rs",
                "numeric-conversion",
                "rust_numeric_conversion_debug_tests",
                "rust_numeric_conversion_release_tests",
            ),
            (
                "RS-NUM-002",
                "examples/quota-ledger/tests/numeric-overflow.rs",
                "numeric-overflow",
                "rust_numeric_overflow_debug_tests",
                "rust_numeric_overflow_release_tests",
            ),
        )
        for rid, test_file, target_name, debug_cap, release_cap in rule_specs:
            base_paths = f"`examples/quota-ledger/src/lib.rs`、`{test_file}`"
            doc_cmd = "`cargo +1.100.1 test --locked -p quota-ledger --doc`"
            debug_cmd = f"`cargo +1.100.1 test --locked -p quota-ledger --test {target_name}`"
            release_cmd = f"`cargo +1.100.1 test --locked --release -p quota-ledger --test {target_name}`"
            debug_only = f"{base_paths}、{debug_cmd}、{doc_cmd}"
            release_only = f"{base_paths}、{release_cmd}、{doc_cmd}"
            release_all_targets = (
                f"{base_paths}、`cargo +1.100.1 test -p quota-ledger --all-targets --release --locked`、{doc_cmd}"
            )
            debug_all_targets = (
                f"{base_paths}、`cargo +1.100.1 test -p quota-ledger --all-targets --locked`、{doc_cmd}"
            )
            workspace_release = (
                f"{base_paths}、`cargo +1.100.1 test --workspace --all-targets --release --locked`、{doc_cmd}"
            )
            both_cmds = f"{base_paths}、{debug_cmd}、{release_cmd}、{doc_cmd}"

            with self.subTest(rule=rid, case="two_separate_commands_pass"):
                ok_doc = _mutate_manual_rule_entries(
                    real_text, rid, body_entries=both_cmds, table_entries=both_cmds
                )
                self.assertEqual(parse_manual_text(ok_doc, repo_root=REPO_ROOT).errors, ())

            # Debug-only (both sides, body-only, table-only, and debug --all-targets) -> missing release_cap
            for case_label, b_val, t_val, exp_prefixes in (
                ("debug_only_both", debug_only, debug_only, (f"Rule {rid}", f"Mapping {rid}")),
                ("debug_only_body", debug_only, None, (f"Rule {rid}",)),
                ("debug_only_table", None, debug_only, (f"Mapping {rid}",)),
                ("debug_all_targets_both", debug_all_targets, debug_all_targets, (f"Rule {rid}", f"Mapping {rid}")),
            ):
                with self.subTest(rule=rid, case=case_label):
                    mutated = _mutate_manual_rule_entries(
                        real_text, rid, body_entries=b_val, table_entries=t_val
                    )
                    res = parse_manual_text(mutated, repo_root=REPO_ROOT)
                    for prefix in exp_prefixes:
                        self.assertTrue(
                            any(prefix in e and release_cap in e for e in res.errors),
                            f"Expected {prefix} missing {release_cap}, got: {res.errors}",
                        )

            # Release-only (--test, --all-targets, --workspace --all-targets, both/single side) -> missing debug_cap
            for case_label, b_val, t_val, exp_prefixes in (
                ("release_only_both", release_only, release_only, (f"Rule {rid}", f"Mapping {rid}")),
                ("release_only_body", release_only, None, (f"Rule {rid}",)),
                ("release_only_table", None, release_only, (f"Mapping {rid}",)),
                ("release_all_targets_both", release_all_targets, release_all_targets, (f"Rule {rid}", f"Mapping {rid}")),
                ("workspace_release_both", workspace_release, workspace_release, (f"Rule {rid}", f"Mapping {rid}")),
            ):
                with self.subTest(rule=rid, case=case_label):
                    mutated = _mutate_manual_rule_entries(
                        real_text, rid, body_entries=b_val, table_entries=t_val
                    )
                    res = parse_manual_text(mutated, repo_root=REPO_ROOT)
                    for prefix in exp_prefixes:
                        self.assertTrue(
                            any(prefix in e and debug_cap in e for e in res.errors),
                            f"Expected {prefix} missing {debug_cap}, got: {res.errors}",
                        )

    def test_rejects_mapping_table_unknown_id_and_level_mismatch(self) -> None:
        real_text = (REPO_ROOT / MANUAL_FILENAME).read_text(encoding="utf-8")

        # Reproduces Codex R1-04 #5: mapping table RS-ERR-001 -> RS-ERR-999
        bad_id = real_text.replace("| `RS-ERR-001` | 【强制】 |", "| `RS-ERR-999` | 【强制】 |")
        res_id = parse_manual_text(bad_id, repo_root=REPO_ROOT)
        self.assertTrue(
            any("unknown/undefined rule ID 'RS-ERR-999'" in e for e in res_id.errors),
            res_id.errors,
        )
        self.assertTrue(
            any("missing from gate mapping table: RS-ERR-001" in e for e in res_id.errors),
            res_id.errors,
        )

        # Reproduces Codex R1-04 #6: mapping table level 【强制】 -> 【推荐】
        bad_level = real_text.replace("| `RS-ERR-001` | 【强制】 |", "| `RS-ERR-001` | 【推荐】 |")
        res_lvl = parse_manual_text(bad_level, repo_root=REPO_ROOT)
        self.assertTrue(
            any("level for RS-ERR-001 is '【推荐】'" in e for e in res_lvl.errors),
            res_lvl.errors,
        )

        # Changing formal rule level (e.g. RS-OWN-001 or RS-OWN-003) must be rejected
        bad_p1_lvl = real_text.replace(
            "- **规则 ID**：`RS-OWN-001`\n- **约束等级**：【推荐】",
            "- **规则 ID**：`RS-OWN-001`\n- **约束等级**：【强制】",
        )
        res_p1 = parse_manual_text(bad_p1_lvl, repo_root=REPO_ROOT)
        self.assertTrue(
            any("RS-OWN-001 constraint level must be '【推荐】'" in e for e in res_p1.errors),
            res_p1.errors,
        )

        # Removing a newly added ownership rule from Section 5 mapping table or mismatching its level must fail
        no_own003_row = "\n".join(
            line for line in real_text.splitlines() if not line.startswith("| `RS-OWN-003` |")
        ) + "\n"
        res_missing_row = parse_manual_text(no_own003_row, repo_root=REPO_ROOT)
        self.assertTrue(
            any("missing from gate mapping table: RS-OWN-003" in e for e in res_missing_row.errors),
            res_missing_row.errors,
        )

        bad_own003_lvl = real_text.replace("| `RS-OWN-003` | 【强制】 |", "| `RS-OWN-003` | 【推荐】 |")
        res_bad_own003 = parse_manual_text(bad_own003_lvl, repo_root=REPO_ROOT)
        self.assertTrue(
            any("level for RS-OWN-003 is '【推荐】'" in e for e in res_bad_own003.errors),
            res_bad_own003.errors,
        )

        # Removing RS-NUM-002 from Section 5 mapping table or mismatching its level must fail
        no_num002_row = "\n".join(
            line for line in real_text.splitlines() if not line.startswith("| `RS-NUM-002` |")
        ) + "\n"
        res_missing_num = parse_manual_text(no_num002_row, repo_root=REPO_ROOT)
        self.assertTrue(
            any("missing from gate mapping table: RS-NUM-002" in e for e in res_missing_num.errors),
            res_missing_num.errors,
        )

        bad_num002_lvl = real_text.replace("| `RS-NUM-002` | 【强制】 |", "| `RS-NUM-002` | 【推荐】 |")
        res_bad_num002 = parse_manual_text(bad_num002_lvl, repo_root=REPO_ROOT)
        self.assertTrue(
            any("level for RS-NUM-002 is '【推荐】'" in e for e in res_bad_num002.errors),
            res_bad_num002.errors,
        )

    def test_real_repository_manual_parses_full_book_and_preserves_baseline_rules(self) -> None:
        result = parse_manual_file(REPO_ROOT)
        self.assertEqual(result.errors, ())
        self.assertEqual(result.version, "0.1.0-dev")
        self.assertGreaterEqual(len(result.rules), 70)

        by_id = {r.rule_id: r for r in result.rules}
        self.assertEqual(len(by_id), len(result.rules))
        for req_id in REQUIRED_RULE_IDS:
            self.assertIn(req_id, by_id)
            self.assertEqual(by_id[req_id].level, EXPECTED_RULE_LEVELS[req_id])
            self.assertFalse(by_id[req_id].is_manual_only, f"Baseline {req_id} must stay automated/hybrid")

        # Verify both automated/hybrid and pure manual-review rules exist and carry part/chapter metadata
        manual_only_rules = [r for r in result.rules if r.is_manual_only]
        automated_rules = [r for r in result.rules if not r.is_manual_only]
        self.assertGreater(len(manual_only_rules), 0)
        self.assertGreater(len(automated_rules), 0)
        for rule in result.rules:
            self.assertTrue(rule.part.startswith("第"), f"{rule.rule_id} missing part heading")
            self.assertTrue(rule.chapter.startswith("第"), f"{rule.rule_id} missing chapter heading")

    def test_p3_fix_01_unified_workspace_capabilities_match_scheduled_runner_and_json_has_no_phantom_release_caps(
        self,
    ) -> None:
        # 1. Static capability matrix for `--workspace` MUST match scheduled runner runs 1:1.
        expected_scheduled_caps = frozenset(
            spec.capability_for_profile(release_mode=rel)
            for spec, rel in scheduled_required_rust_test_runs()
        )
        actual_scheduled_caps = _scheduled_workspace_rust_test_capabilities(REPO_ROOT)
        self.assertEqual(actual_scheduled_caps, expected_scheduled_caps)

        ws_caps = _phase_capabilities("--workspace", REPO_ROOT)
        self.assertIn("rust_numeric_conversion_release_tests", ws_caps)
        self.assertIn("rust_numeric_overflow_release_tests", ws_caps)
        for phantom_cap in (
            "rust_contract_tests_release",
            "rust_cli_tests_release",
            "rust_ownership_tests_release",
            "rust_text_collection_tests_release",
            "rust_concurrency_resource_tests_release",
        ):
            self.assertNotIn(phantom_cap, ws_caps)

        # 2. Direct `cargo test --release` still accurately parses its selected package/target.
        _, direct_rel_caps, direct_rel_errs = _validate_verification_entry(
            "cargo +1.100.1 test --locked --release -p retry-config --test contract",
            REPO_ROOT,
        )
        self.assertEqual(direct_rel_errs, [])
        self.assertEqual(direct_rel_caps, frozenset({"rust_contract_tests_release"}))

        # 3. Real CLI `--list-rules --json` output must NEVER emit phantom `*_release` capabilities.
        out_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf):
            rc = verify_cli.main(["--list-rules", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out_buf.getvalue())
        self.assertEqual(payload["manual_version"], "0.1.0-dev")
        self.assertGreaterEqual(payload["rule_count"], 70)
        self.assertEqual(payload["verification_method_counts"]["性能基准"], 0)
        self.assertEqual(
            payload["manual_only_count"] + payload["automated_or_hybrid_count"],
            payload["rule_count"],
        )
        for rule_dict in payload["rules"]:
            for cap in rule_dict["verification_capabilities"]:
                self.assertFalse(
                    cap.endswith("_release"),
                    f"Rule {rule_dict['id']} leaked phantom release capability {cap!r}",
                )

    def test_manual_review_rules_parse_strictly_and_reject_vague_or_fake_automation(self) -> None:
        valid_manual_doc = """# 现代 Rust 开发手册（凌霄版）

- **手册版本**：`0.1.0-dev`

## 第一篇 基础编码规约

### 第1章 模块组织

### RS-MOD-099：测试合法人工评审规则

- **规则 ID**：`RS-MOD-099`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：crate 的模块导出边界；判定条件：内部实现限定为 `pub(crate)` 且无通配符导出；提交证据：PR 评审记录确认可见性合理。
- **自动化边界**：本条为纯人工评审规则，编译器无法判定可见性是否符合领域分层意图。

#### 要求
合理收口模块边界。

#### 理由
减少公共维护面。

#### 正例
采用显式 `pub(crate)` 隔离内部辅助类型。

#### 反例
把全部内部类型直接标为 `pub`。

#### 例外与边界
小型内部脚本可按需简化。

#### 参考资料
- [Rust Book](https://doc.rust-lang.org/book/)

## 附录：可执行规则字典与自动化门禁映射

<!-- GENERATED:RULE_MAPPING_TABLE:START -->
| 规则 ID | 约束等级 | 验证方式 | 已接入的实际验证入口 / 人工检查焦点 | 自动化真实覆盖范围 | 必须由人工评审或补充测试把关的边界 |
| --- | --- | --- | --- | --- | --- |
| `RS-MOD-099` | 【推荐】 | `人工评审` | 审查crate 的模块导出边界 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则，编译器无法判定可见性是否符合领域分层意图。 |
<!-- GENERATED:RULE_MAPPING_TABLE:END -->
"""
        # 1. Valid manual-review rule parses cleanly into structured dictionary with zero auto caps.
        ok = parse_manual_text(valid_manual_doc, repo_root=REPO_ROOT, required_rule_ids=())
        self.assertEqual(ok.errors, ())
        self.assertEqual(len(ok.rules), 1)
        rule = ok.rules[0]
        self.assertTrue(rule.is_manual_only)
        self.assertEqual(rule.verification_methods, ("人工评审",))
        self.assertEqual(rule.verification_capabilities, ())
        self.assertIn("检查对象：", rule.manual_review_requirements)
        self.assertTrue(rule.to_dict()["is_manual_only"])

        # 2. Missing or vague manual review requirements ("人工检查" only) must fail.
        vague = valid_manual_doc.replace(
            "检查对象：crate 的模块导出边界；判定条件：内部实现限定为 `pub(crate)` 且无通配符导出；提交证据：PR 评审记录确认可见性合理。",
            "人工检查",
        )
        res_vague = parse_manual_text(vague, repo_root=REPO_ROOT, required_rule_ids=())
        self.assertTrue(any("too short" in e for e in res_vague.errors), res_vague.errors)
        self.assertTrue(any("missing required section" in e for e in res_vague.errors), res_vague.errors)

        no_req = valid_manual_doc.replace(
            "- **人工检查要求**：检查对象：crate 的模块导出边界；判定条件：内部实现限定为 `pub(crate)` 且无通配符导出；提交证据：PR 评审记录确认可见性合理。\n",
            "",
        )
        res_no_req = parse_manual_text(no_req, repo_root=REPO_ROOT, required_rule_ids=())
        self.assertTrue(any("must specify '人工检查要求'" in e for e in res_no_req.errors), res_no_req.errors)

        # 3. Pure manual rule trying to claim automated `验证入口` or fake CLI command in mapping table must fail.
        fake_body = valid_manual_doc.replace(
            "- **验证方式**：`人工评审`\n",
            "- **验证方式**：`人工评审`\n- **验证入口**：`python -B scripts/verify.py --rules`\n",
        )
        res_fake_body = parse_manual_text(fake_body, repo_root=REPO_ROOT, required_rule_ids=())
        self.assertTrue(any("instead of automated '验证入口'" in e for e in res_fake_body.errors), res_fake_body.errors)

        fake_table_cmd = valid_manual_doc.replace(
            "审查crate 的模块导出边界",
            "`cargo +1.100.1 check --workspace --locked`",
        )
        res_fake_tcmd = parse_manual_text(fake_table_cmd, repo_root=REPO_ROOT, required_rule_ids=())
        self.assertTrue(any("must not claim automated command" in e for e in res_fake_tcmd.errors), res_fake_tcmd.errors)

        fake_table_auto = valid_manual_doc.replace(
            "无自动化门禁（纯人工评审）",
            "已全部通过自动化测试门禁验证",
        )
        res_fake_auto = parse_manual_text(fake_table_auto, repo_root=REPO_ROOT, required_rule_ids=())
        self.assertTrue(any("must state no automated gate" in e for e in res_fake_auto.errors), res_fake_auto.errors)

        # 4. Mapping table method mismatch must fail.
        method_mismatch = valid_manual_doc.replace(
            "| `RS-MOD-099` | 【推荐】 | `人工评审` |",
            "| `RS-MOD-099` | 【推荐】 | `静态检查`、`人工评审` |",
        )
        res_mm = parse_manual_text(method_mismatch, repo_root=REPO_ROOT, required_rule_ids=())
        self.assertTrue(any("do not match formal rule methods" in e for e in res_mm.errors), res_mm.errors)

    def test_rejects_downgrading_baseline_automated_rules_to_manual_only(self) -> None:
        real_text = (REPO_ROOT / MANUAL_FILENAME).read_text(encoding="utf-8")
        for rid in ("RS-OWN-001", "RS-ERR-002", "RS-NUM-001", "RS-AGT-001"):
            with self.subTest(downgraded_rule=rid):
                body_pat = re.compile(
                    rf"(### {re.escape(rid)}：.+?\n(?:.*?\n)*?)- \*\*验证方式\*\*：.+?\n- \*\*验证入口\*\*：.+?\n"
                )
                mutated, n = body_pat.subn(
                    r"\g<1>- **验证方式**：`人工评审`\n"
                    "- **人工检查要求**：检查对象：测试降级；判定条件：不应允许降级基线自动化规则；提交证据：应被拦截。\n",
                    real_text,
                    count=1,
                )
                self.assertEqual(n, 1)
                row_pat = re.compile(
                    rf"^(\|\s*`{re.escape(rid)}`\s*\|\s*[^|]+\|\s*)[^|]+(\|\s*)[^|]+(\|\s*)[^|]+(\|.*)$",
                    re.MULTILINE,
                )
                mutated, rn = row_pat.subn(
                    r"\g<1>`人工评审` \g<2>尝试降级原有自动化基线规则 \g<3>无自动化门禁（纯人工评审） \g<4>",
                    mutated,
                    count=1,
                )
                self.assertEqual(rn, 1)
                res = parse_manual_text(mutated, repo_root=REPO_ROOT)
                self.assertTrue(
                    any(rid in e and "cannot be downgraded to pure 人工评审" in e for e in res.errors),
                    f"Downgrading {rid} must fail, got: {res.errors}",
                )

    def test_rejects_unintegrated_tools_benchmark_method_and_missing_paths(self) -> None:
        unintegrated_entries = (
            ("miri", "cargo +1.100.1 miri test", "unintegrated tool"),
            ("nextest", "cargo +1.100.1 nextest run", "unintegrated tool"),
            ("criterion_bench", "cargo +1.100.1 bench --workspace", "unintegrated tool"),
            ("nightly_toolchain", "cargo +nightly test --workspace", "unintegrated tool"),
            ("missing_path", "examples/does-not-exist/src/lib.rs", "does not exist"),
        )
        for label, entry, expected_substr in unintegrated_entries:
            with self.subTest(case=label):
                _, caps, errs = _validate_verification_entry(entry, REPO_ROOT)
                self.assertEqual(caps, frozenset())
                self.assertTrue(any(expected_substr in e for e in errs), errs)

        # Declaring `性能基准` as an active verification method must be rejected (no benchmark runner integrated).
        bench_doc = VALID_RULE_TEMPLATE.replace(
            "- **验证方式**：`运行期测试`、`人工评审`",
            "- **验证方式**：`性能基准`、`人工评审`",
        ).replace(
            "| `RS-ERR-001` | 【强制】 | `运行期测试`、`人工评审` |",
            "| `RS-ERR-001` | 【强制】 | `性能基准`、`人工评审` |",
        )
        res_bench = parse_manual_text(bench_doc, repo_root=REPO_ROOT, required_rule_ids=("RS-ERR-001",))
        self.assertTrue(
            any("性能基准" in e and "no active integrated gate" in e for e in res_bench.errors),
            res_bench.errors,
        )

    def test_adding_new_rule_and_reordering_chapters_preserves_clean_parsing(self) -> None:
        real_text = (REPO_ROOT / MANUAL_FILENAME).read_text(encoding="utf-8")

        # 1. Add a brand-new manual rule + matching Appendix row and verify clean parse.
        extra_rule = """
### RS-PERF-099：可扩展性回归测试临时规则

- **规则 ID**：`RS-PERF-099`
- **约束等级**：【参考】
- **适用场景**：`APP`、`LIB`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：新增扩展条款解析能力；判定条件：无需硬编码规则总数即可动态解析；提交证据：自测通过。
- **自动化边界**：用于证明新增规则与调整章节顺序不会破坏解析器。

#### 要求
支持动态扩展规则。

#### 理由
保持手册作为单一事实源。

#### 正例
在正文与附录同步新增条款。

#### 反例
在测试脚本中写死全书规则总数。

#### 例外与边界
不涉及对外发布变更。

#### 参考资料
- [Rust Book](https://doc.rust-lang.org/book/)

---
"""
        def _sync_generated_appendix(md: str) -> str:
            parsed_body = parse_manual_text(md, repo_root=REPO_ROOT, check_mapping_table=False)
            self.assertEqual(parsed_body.errors, (), parsed_body.errors)
            rendered = render_appendix_mapping_table(parsed_body.rules)
            start_token = f"\n{APPENDIX_START_MARKER}\n"
            end_token = f"\n{APPENDIX_END_MARKER}\n"
            s_idx = md.index(start_token) + len(start_token)
            e_idx = md.index(end_token, s_idx)
            return md[:s_idx] + rendered + md[e_idx:]

        extended_raw = real_text.replace(
            "\n## 附录：可执行规则字典与自动化门禁映射",
            f"{extra_rule}\n## 附录：可执行规则字典与自动化门禁映射",
            1,
        )
        # Before regenerating Appendix, missing row must fail.
        res_miss = parse_manual_text(extended_raw, repo_root=REPO_ROOT)
        self.assertTrue(
            any("missing from gate mapping table: RS-PERF-099" in e for e in res_miss.errors),
            res_miss.errors,
        )

        # After deterministic regeneration of the Appendix block, it parses cleanly with zero hardcoded count.
        extended = _sync_generated_appendix(extended_raw)
        res_ext = parse_manual_text(extended, repo_root=REPO_ROOT)
        self.assertEqual(res_ext.errors, (), res_ext.errors)
        self.assertTrue(any(r.rule_id == "RS-PERF-099" for r in res_ext.rules))

        # 2. Duplicate new rule ID must fail.
        dup_new = extended.replace(
            "\n## 附录：可执行规则字典与自动化门禁映射",
            "\n### RS-PERF-099：重复新增编号\n- **规则 ID**：`RS-PERF-099`\n\n## 附录：可执行规则字典与自动化门禁映射",
            1,
        )
        res_dup = parse_manual_text(dup_new, repo_root=REPO_ROOT)
        self.assertTrue(any("Duplicate rule ID 'RS-PERF-099'" in e for e in res_dup.errors), res_dup.errors)

        # 3. Reordering Chapter 20 and Chapter 21 without regenerating Appendix is caught as drift;
        # after regenerating Appendix, reordering parses cleanly!
        ch20_marker = "### 第20章 性能分析与优化"
        ch21_marker = "### 第21章 测试、文档测试与质量门禁"
        part8_marker = "## 第八篇 AI 智能体协同编码"
        i20 = real_text.index(ch20_marker)
        i21 = real_text.index(ch21_marker)
        ip8 = real_text.index(part8_marker)
        reordered_stale = real_text[:i20] + real_text[i21:ip8] + real_text[i20:i21] + real_text[ip8:]
        res_reordered_stale = parse_manual_text(reordered_stale, repo_root=REPO_ROOT)
        self.assertTrue(
            any("out of sync with formal rules" in e for e in res_reordered_stale.errors),
            res_reordered_stale.errors,
        )
        reordered_synced = _sync_generated_appendix(reordered_stale)
        res_reordered = parse_manual_text(reordered_synced, repo_root=REPO_ROOT)
        self.assertEqual(res_reordered.errors, (), res_reordered.errors)
        self.assertEqual(len(res_reordered.rules), len(parse_manual_file(REPO_ROOT).rules))


class TestLicenseEncodingAndVersionChecks(unittest.TestCase):
    def test_detects_utf8_bom_crlf_and_missing_trailing_newline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bom.md").write_bytes(b"\xef\xbb\xbfhello\n")
            (root / "crlf.rs").write_bytes(b"fn main() {}\r\n")
            (root / "no_eof.txt").write_bytes(b"missing newline")
            (root / "script.bat").write_bytes(b"@echo off\r\n")

            checked, errors = check_text_encoding_and_eol(root)
            self.assertEqual(checked, 4)
            self.assertTrue(any("UTF-8 BOM detected: bom.md" in e for e in errors))
            self.assertTrue(any("CR character detected in LF-only file: crlf.rs" in e for e in errors))
            self.assertTrue(any("Missing trailing newline: no_eof.txt" in e for e in errors))
            self.assertFalse(any("script.bat" in e for e in errors))

    def test_license_sha256_integrity_and_tampering_matrix(self) -> None:
        # 1. Real repository LICENSE passes cleanly
        self.assertEqual(check_license_file(REPO_ROOT), [])

        real_lines = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8").splitlines(keepends=True)
        self.assertEqual(len(real_lines), 201)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            # 2. Missing LICENSE
            self.assertTrue(any("Missing root LICENSE" in e for e in check_license_file(root)))

            # 3. Replaced with MIT license
            (root / "LICENSE").write_text("MIT License\nPermission is hereby granted...\n", encoding="utf-8", newline="\n")
            mit_errs = check_license_file(root)
            self.assertTrue(any("SHA-256 mismatch" in e for e in mit_errs), mit_errs)
            self.assertTrue(any("truncated" in e for e in mit_errs), mit_errs)

            # 4. Reproduces Codex R2-03: delete full Section 2 (Grant of Copyright License, lines 66..72 -> 194 lines)
            no_sec2 = "".join(real_lines[:65] + real_lines[72:])
            self.assertEqual(len(no_sec2.splitlines()), 194)
            (root / "LICENSE").write_text(no_sec2, encoding="utf-8", newline="\n")
            sec2_errs = check_license_file(root)
            self.assertTrue(any("SHA-256 mismatch" in e for e in sec2_errs), sec2_errs)

            # 5. Delete middle grant wording while preserving all 5 markers and >=190 lines
            del_middle = "".join(real_lines).replace(
                "      work stoppage, computer failure or malfunction, or any and all\n",
                "",
            )
            self.assertEqual(len(del_middle.splitlines()), 200)
            (root / "LICENSE").write_text(del_middle, encoding="utf-8", newline="\n")
            mid_errs = check_license_file(root)
            self.assertTrue(any("SHA-256 mismatch" in e for e in mid_errs), mid_errs)

            # 6. Modify substantive text while keeping exact same 201 line count
            same_lines_tampered = "".join(real_lines).replace(
                "worldwide, non-exclusive, no-charge, royalty-free, irrevocable",
                "regional, exclusive, paid-only, royalty-bearing, revocable",
            )
            self.assertEqual(len(same_lines_tampered.splitlines()), 201)
            (root / "LICENSE").write_text(same_lines_tampered, encoding="utf-8", newline="\n")
            tamper_errs = check_license_file(root)
            self.assertTrue(any("SHA-256 mismatch" in e for e in tamper_errs), tamper_errs)

            # 7. Truncate APPENDIX section
            no_appendix = "".join(real_lines[:177])
            (root / "LICENSE").write_text(no_appendix, encoding="utf-8", newline="\n")
            app_errs = check_license_file(root)
            self.assertTrue(any("SHA-256 mismatch" in e for e in app_errs), app_errs)
            self.assertTrue(any("APPENDIX" in e for e in app_errs), app_errs)

    def test_detects_stale_doc_wording_and_metadata_license_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "LICENSE").write_text("Apache License\n", encoding="utf-8")
            (root / "README.md").write_text(
                "# Doc\nVersion 9.9.9\n许可拟采用 Apache-2.0，尚待维护者正式确认。\n",
                encoding="utf-8",
            )
            doc_errors = check_docs_version_and_hygiene(root, "0.1.0-dev")
            self.assertTrue(any("README.md" in e and "Expected manual version" in e for e in doc_errors))
            self.assertTrue(any("Stale unconfirmed-license wording" in e for e in doc_errors))
            self.assertTrue(any("must state Apache License 2.0" in e for e in doc_errors))

            meta_errors = verify_cargo_metadata_alignment(
                {
                    "packages": [
                        {
                            "name": "retry-config",
                            "edition": "2024",
                            "rust_version": "1.85",
                            "license": "MIT",
                            "publish": [],
                            "manifest_path": "examples/retry-config/Cargo.toml",
                            "targets": [
                                {
                                    "name": "contract",
                                    "kind": ["test"],
                                    "src_path": "examples/retry-config/tests/contract.rs",
                                    "test": True,
                                },
                                {
                                    "name": "cli",
                                    "kind": ["test"],
                                    "src_path": "examples/retry-config/tests/cli.rs",
                                    "test": True,
                                },
                            ],
                        }
                    ]
                },
                ("examples/retry-config",),
                required_test_targets=tuple(
                    t for t in REQUIRED_RUST_TEST_TARGETS if t.package == "retry-config"
                ),
            )
            self.assertTrue(any("license is 'MIT'" in e for e in meta_errors))

    def test_detects_missing_root_member_or_fixture_license_inheritance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            temp_repo = Path(tmp) / "repo"
            temp_repo.mkdir()
            for fname in ("Cargo.toml", "rust-toolchain.toml", "rustfmt.toml", "LICENSE"):
                shutil.copy2(REPO_ROOT / fname, temp_repo / fname)
            for member in REQUIRED_WORKSPACE_MEMBERS:
                shutil.copytree(REPO_ROOT / member, temp_repo / member)
            shutil.copytree(REPO_ROOT / "fixtures", temp_repo / "fixtures")

            # Remove license.workspace = true from formal members and fixtures
            for rel_manifest in (
                "examples/retry-config/Cargo.toml",
                "examples/label-catalog/Cargo.toml",
                "examples/quota-ledger/Cargo.toml",
                "examples/state-gate/Cargo.toml",
                "fixtures/ownership/ok_borrow_read/Cargo.toml",
                "fixtures/ownership/err_conflicting_borrow/Cargo.toml",
                "fixtures/semantic/bad_default_fallback/Cargo.toml",
            ):
                with self.subTest(manifest=rel_manifest):
                    mpath = temp_repo / rel_manifest
                    orig = mpath.read_text(encoding="utf-8")
                    mpath.write_text(
                        orig.replace("license.workspace = true\n", ""),
                        encoding="utf-8",
                        newline="\n",
                    )
                    _, errs = check_workspace_and_toolchain_config(temp_repo)
                    self.assertTrue(
                        any(rel_manifest in e and "license.workspace = true" in e for e in errs),
                        errs,
                    )
                    mpath.write_text(orig, encoding="utf-8", newline="\n")

            # Change root Cargo.toml license to MIT
            root_toml = temp_repo / "Cargo.toml"
            root_toml.write_text(
                root_toml.read_text(encoding="utf-8").replace('license = "Apache-2.0"', 'license = "MIT"'),
                encoding="utf-8",
                newline="\n",
            )
            _, root_errs = check_workspace_and_toolchain_config(temp_repo)
            self.assertTrue(any("workspace.package.license" in e for e in root_errs), root_errs)


if __name__ == "__main__":
    unittest.main()
