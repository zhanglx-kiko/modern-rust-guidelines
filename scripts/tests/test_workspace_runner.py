"""Regression tests for required Rust integration test targets, cargo metadata, and libtest execution (R3-01)."""

from __future__ import annotations

import copy
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.verify_lib import (
    EXPECTED_DEV_TOOLCHAIN,
    EXPECTED_MSRV_TOOLCHAIN,
    REQUIRED_RUST_TEST_TARGETS,
    REQUIRED_WORKSPACE_MEMBERS,
    RequiredRustTestTarget,
    scheduled_required_rust_test_runs,
)
from scripts.verify_lib.manual import _scheduled_workspace_rust_test_capabilities
from scripts.verify_lib.repo_checks import (
    check_required_rust_test_target_manifest,
    check_workspace_and_toolchain_config,
    load_workspace_members,
    verify_cargo_metadata_alignment,
)
from scripts.verify_lib.runner import (
    REQUIRED_TEST_CARGO_ENV,
    evaluate_libtest_target_output,
    run_cmd,
    run_required_rust_test_targets,
)

CONTRACT_SPEC = next(t for t in REQUIRED_RUST_TEST_TARGETS if t.target_name == "contract")
CLI_SPEC = next(t for t in REQUIRED_RUST_TEST_TARGETS if t.target_name == "cli")
OWNERSHIP_SPEC = next(t for t in REQUIRED_RUST_TEST_TARGETS if t.target_name == "ownership")
TEXT_COLLECTION_SPEC = next(t for t in REQUIRED_RUST_TEST_TARGETS if t.target_name == "text-and-collections")
CONVERSION_SPEC = next(t for t in REQUIRED_RUST_TEST_TARGETS if t.target_name == "numeric-conversion")
OVERFLOW_SPEC = next(t for t in REQUIRED_RUST_TEST_TARGETS if t.target_name == "numeric-overflow")
CONCURRENCY_SPEC = next(t for t in REQUIRED_RUST_TEST_TARGETS if t.target_name == "concurrency")


def _sample_metadata(repo_root: Path) -> dict[str, object]:
    return {
        "packages": [
            {
                "name": "retry-config",
                "edition": "2024",
                "rust_version": "1.85",
                "license": "Apache-2.0",
                "publish": [],
                "manifest_path": str(repo_root / "examples/retry-config/Cargo.toml"),
                "targets": [
                    {
                        "name": "retry_config",
                        "kind": ["lib"],
                        "src_path": str(repo_root / "examples/retry-config/src/lib.rs"),
                        "test": True,
                    },
                    {
                        "name": "retry-config",
                        "kind": ["bin"],
                        "src_path": str(repo_root / "examples/retry-config/src/main.rs"),
                        "test": True,
                    },
                    {
                        "name": "contract",
                        "kind": ["test"],
                        "src_path": str(repo_root / "examples/retry-config/tests/contract.rs"),
                        "test": True,
                    },
                    {
                        "name": "cli",
                        "kind": ["test"],
                        "src_path": str(repo_root / "examples/retry-config/tests/cli.rs"),
                        "test": True,
                    },
                ],
            },
            {
                "name": "label-catalog",
                "edition": "2024",
                "rust_version": "1.85",
                "license": "Apache-2.0",
                "publish": [],
                "manifest_path": str(repo_root / "examples/label-catalog/Cargo.toml"),
                "targets": [
                    {
                        "name": "label_catalog",
                        "kind": ["lib"],
                        "src_path": str(repo_root / "examples/label-catalog/src/lib.rs"),
                        "test": True,
                    },
                    {
                        "name": "ownership",
                        "kind": ["test"],
                        "src_path": str(repo_root / "examples/label-catalog/tests/ownership.rs"),
                        "test": True,
                    },
                    {
                        "name": "text-and-collections",
                        "kind": ["test"],
                        "src_path": str(repo_root / "examples/label-catalog/tests/text-and-collections.rs"),
                        "test": True,
                    },
                ],
            },
            {
                "name": "quota-ledger",
                "edition": "2024",
                "rust_version": "1.85",
                "license": "Apache-2.0",
                "publish": [],
                "manifest_path": str(repo_root / "examples/quota-ledger/Cargo.toml"),
                "targets": [
                    {
                        "name": "quota_ledger",
                        "kind": ["lib"],
                        "src_path": str(repo_root / "examples/quota-ledger/src/lib.rs"),
                        "test": True,
                    },
                    {
                        "name": "numeric-conversion",
                        "kind": ["test"],
                        "src_path": str(repo_root / "examples/quota-ledger/tests/numeric-conversion.rs"),
                        "test": True,
                    },
                    {
                        "name": "numeric-overflow",
                        "kind": ["test"],
                        "src_path": str(repo_root / "examples/quota-ledger/tests/numeric-overflow.rs"),
                        "test": True,
                    },
                ],
            },
            {
                "name": "state-gate",
                "edition": "2024",
                "rust_version": "1.85",
                "license": "Apache-2.0",
                "publish": [],
                "manifest_path": str(repo_root / "examples/state-gate/Cargo.toml"),
                "targets": [
                    {
                        "name": "state_gate",
                        "kind": ["lib"],
                        "src_path": str(repo_root / "examples/state-gate/src/lib.rs"),
                        "test": True,
                    },
                    {
                        "name": "concurrency",
                        "kind": ["test"],
                        "src_path": str(repo_root / "examples/state-gate/tests/concurrency.rs"),
                        "test": True,
                    },
                ],
            },
        ]
    }


def _copy_minimal_workspace(dest: Path) -> None:
    for fname in ("Cargo.toml", "Cargo.lock", "rust-toolchain.toml", "rustfmt.toml", "LICENSE"):
        shutil.copy2(REPO_ROOT / fname, dest / fname)
    for member in REQUIRED_WORKSPACE_MEMBERS:
        shutil.copytree(REPO_ROOT / member, dest / member)
    shutil.copytree(REPO_ROOT / "fixtures", dest / "fixtures")


class TestRustTargetMetadataAndManifestConfig(unittest.TestCase):
    def test_valid_metadata_and_extra_legitimate_test_target_pass(self) -> None:
        ws = Path("/ws")
        meta = _sample_metadata(ws)
        self.assertEqual(
            verify_cargo_metadata_alignment(
                meta, REQUIRED_WORKSPACE_MEMBERS, repo_root=ws, case_insensitive=False
            ),
            [],
        )

        # Adding an extra legitimate test target AND an extra future workspace member must not cause false failure
        meta_extra = copy.deepcopy(meta)
        meta_extra["packages"][0]["targets"].append(
            {
                "name": "extra_smoke",
                "kind": ["test"],
                "src_path": str(ws / "examples/retry-config/tests/extra_smoke.rs"),
                "test": True,
            }
        )
        meta_extra["packages"].append(
            {
                "name": "future-sample",
                "edition": "2024",
                "rust_version": "1.85",
                "license": "Apache-2.0",
                "publish": [],
                "manifest_path": str(ws / "examples/future-sample/Cargo.toml"),
                "targets": [
                    {
                        "name": "future_sample",
                        "kind": ["lib"],
                        "src_path": str(ws / "examples/future-sample/src/lib.rs"),
                        "test": True,
                    }
                ],
            }
        )
        self.assertEqual(
            verify_cargo_metadata_alignment(
                meta_extra,
                REQUIRED_WORKSPACE_MEMBERS + ("examples/future-sample",),
                repo_root=ws,
                case_insensitive=False,
            ),
            [],
        )

    def test_load_workspace_members_resolves_multi_member_standalone(self) -> None:
        members, errs = load_workspace_members(REPO_ROOT)
        self.assertEqual(errs, [])
        self.assertEqual(members, REQUIRED_WORKSPACE_MEMBERS)

        with tempfile.TemporaryDirectory() as tmp:
            temp_repo = Path(tmp) / "repo"
            temp_repo.mkdir()
            _copy_minimal_workspace(temp_repo)
            root_toml = temp_repo / "Cargo.toml"
            orig_root = root_toml.read_text(encoding="utf-8")
            for removed_member in ("examples/label-catalog", "examples/quota-ledger", "examples/state-gate"):
                with self.subTest(removed_member=removed_member):
                    mutated_root = orig_root.replace(f'    "{removed_member}",\n', "")
                    self.assertNotEqual(mutated_root, orig_root)
                    root_toml.write_text(mutated_root, encoding="utf-8", newline="\n")
                    _, miss_errs = load_workspace_members(temp_repo)
                    self.assertTrue(
                        any(removed_member in e for e in miss_errs),
                        miss_errs,
                    )
                    root_toml.write_text(orig_root, encoding="utf-8", newline="\n")

    def test_metadata_rejects_missing_wrong_kind_wrong_src_and_impersonated_targets(self) -> None:
        ws = Path("/ws")
        base = _sample_metadata(ws)

        # 1. Missing CLI target
        m_no_cli = copy.deepcopy(base)
        m_no_cli["packages"][0]["targets"] = [
            t for t in m_no_cli["packages"][0]["targets"] if t["name"] != "cli"
        ]
        errs = verify_cargo_metadata_alignment(
            m_no_cli, REQUIRED_WORKSPACE_MEMBERS, repo_root=ws, case_insensitive=False
        )
        self.assertTrue(any("missing required integration test target 'cli'" in e for e in errs), errs)

        # 2. Missing contract target
        m_no_contract = copy.deepcopy(base)
        m_no_contract["packages"][0]["targets"] = [
            t for t in m_no_contract["packages"][0]["targets"] if t["name"] != "contract"
        ]
        errs = verify_cargo_metadata_alignment(
            m_no_contract, REQUIRED_WORKSPACE_MEMBERS, repo_root=ws, case_insensitive=False
        )
        self.assertTrue(
            any("missing required integration test target 'contract'" in e for e in errs), errs
        )

        # 2b. Missing label-catalog ownership target
        m_no_ownership = copy.deepcopy(base)
        m_no_ownership["packages"][1]["targets"] = [
            t for t in m_no_ownership["packages"][1]["targets"] if t["name"] != "ownership"
        ]
        errs = verify_cargo_metadata_alignment(
            m_no_ownership, REQUIRED_WORKSPACE_MEMBERS, repo_root=ws, case_insensitive=False
        )
        self.assertTrue(
            any("Package 'label-catalog' missing required integration test target 'ownership'" in e for e in errs),
            errs,
        )

        # 2c. Missing quota-ledger numeric-conversion target
        m_no_conv = copy.deepcopy(base)
        m_no_conv["packages"][2]["targets"] = [
            t for t in m_no_conv["packages"][2]["targets"] if t["name"] != "numeric-conversion"
        ]
        errs = verify_cargo_metadata_alignment(
            m_no_conv, REQUIRED_WORKSPACE_MEMBERS, repo_root=ws, case_insensitive=False
        )
        self.assertTrue(
            any(
                "Package 'quota-ledger' missing required integration test target 'numeric-conversion'"
                in e
                for e in errs
            ),
            errs,
        )

        # 3. All required test targets missing
        m_no_both = copy.deepcopy(base)
        for pkg in m_no_both["packages"]:
            pkg["targets"] = [t for t in pkg["targets"] if t["kind"] != ["test"]]
        errs = verify_cargo_metadata_alignment(
            m_no_both, REQUIRED_WORKSPACE_MEMBERS, repo_root=ws, case_insensitive=False
        )
        self.assertTrue(any("'contract'" in e for e in errs), errs)
        self.assertTrue(any("'cli'" in e for e in errs), errs)
        self.assertTrue(any("'ownership'" in e for e in errs), errs)
        self.assertTrue(any("'text-and-collections'" in e for e in errs), errs)
        self.assertTrue(any("'numeric-conversion'" in e for e in errs), errs)
        self.assertTrue(any("'numeric-overflow'" in e for e in errs), errs)
        self.assertTrue(any("'concurrency'" in e for e in errs), errs)

        # 4. Right name but wrong target kind (bin instead of test)
        m_wrong_kind = copy.deepcopy(base)
        for t in m_wrong_kind["packages"][0]["targets"]:
            if t["name"] == "contract":
                t["kind"] = ["bin"]
        errs = verify_cargo_metadata_alignment(
            m_wrong_kind, REQUIRED_WORKSPACE_MEMBERS, repo_root=ws, case_insensitive=False
        )
        self.assertTrue(any("kind=['bin']" in e for e in errs), errs)

        # 5. Right name but wrong src_path
        m_wrong_src = copy.deepcopy(base)
        for t in m_wrong_src["packages"][1]["targets"]:
            if t["name"] == "ownership":
                t["src_path"] = str(ws / "examples/label-catalog/tests/other.rs")
        errs = verify_cargo_metadata_alignment(
            m_wrong_src, REQUIRED_WORKSPACE_MEMBERS, repo_root=ws, case_insensitive=False
        )
        self.assertTrue(any("src_path=" in e and "ownership" in e for e in errs), errs)

        # 6. test = false or required-features gating on target
        m_disabled = copy.deepcopy(base)
        for t in m_disabled["packages"][0]["targets"]:
            if t["name"] == "contract":
                t["test"] = False
            if t["name"] == "cli":
                t["required-features"] = ["extra"]
        errs = verify_cargo_metadata_alignment(
            m_disabled, REQUIRED_WORKSPACE_MEMBERS, repo_root=ws, case_insensitive=False
        )
        self.assertTrue(any("test=False" in e for e in errs), errs)
        self.assertTrue(any("required-features=['extra']" in e for e in errs), errs)

        # 7. Target with same name on ANOTHER package cannot impersonate retry-config or label-catalog
        m_other_pkg = copy.deepcopy(m_no_contract)
        m_other_pkg["packages"].append(
            {
                "name": "other-pkg",
                "edition": "2024",
                "rust_version": "1.85",
                "license": "Apache-2.0",
                "publish": [],
                "manifest_path": str(ws / "examples/other-pkg/Cargo.toml"),
                "targets": [
                    {
                        "name": "contract",
                        "kind": ["test"],
                        "src_path": str(ws / "examples/retry-config/tests/contract.rs"),
                        "test": True,
                    }
                ],
            }
        )
        errs = verify_cargo_metadata_alignment(
            m_other_pkg,
            REQUIRED_WORKSPACE_MEMBERS + ("examples/other-pkg",),
            repo_root=ws,
            case_insensitive=False,
        )
        self.assertTrue(
            any("Package 'retry-config' missing required integration test target 'contract'" in e for e in errs),
            errs,
        )

    def test_manifest_autotests_false_requires_explicit_equivalent_test_targets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            temp_repo = Path(tmp) / "repo"
            temp_repo.mkdir()
            _copy_minimal_workspace(temp_repo)

            # Baseline passes
            _, base_errs = check_workspace_and_toolchain_config(temp_repo)
            self.assertEqual(base_errs, [])

            pkg_manifest = temp_repo / "examples/retry-config/Cargo.toml"
            orig = pkg_manifest.read_text(encoding="utf-8")

            # 1. autotests = false WITHOUT explicit [[test]] -> rejected for both contract and cli
            no_auto = orig.replace("publish = false\n", "publish = false\nautotests = false\n")
            pkg_manifest.write_text(no_auto, encoding="utf-8", newline="\n")
            _, errs = check_workspace_and_toolchain_config(temp_repo)
            self.assertTrue(any("autotests = false" in e and "'contract'" in e for e in errs), errs)
            self.assertTrue(any("autotests = false" in e and "'cli'" in e for e in errs), errs)

            # 2. autotests = false WITH explicit equivalent [[test]] targets -> accepted!
            with_explicit = (
                no_auto
                + '\n[[test]]\nname = "contract"\npath = "tests/contract.rs"\n'
                + '\n[[test]]\nname = "cli"\npath = "tests/cli.rs"\n'
            )
            pkg_manifest.write_text(with_explicit, encoding="utf-8", newline="\n")
            _, explicit_errs = check_workspace_and_toolchain_config(temp_repo)
            self.assertEqual(explicit_errs, [])

            # 3. Explicit [[test]] with wrong path, test=false, harness=false, or required-features -> rejected
            bad_variants = (
                (
                    "wrong_path",
                    no_auto + '\n[[test]]\nname = "contract"\npath = "tests/other.rs"\n',
                    "tests/other.rs",
                ),
                (
                    "test_false",
                    no_auto + '\n[[test]]\nname = "contract"\npath = "tests/contract.rs"\ntest = false\n',
                    "test = false",
                ),
                (
                    "harness_false",
                    no_auto + '\n[[test]]\nname = "contract"\npath = "tests/contract.rs"\nharness = false\n',
                    "harness = false",
                ),
                (
                    "required_features",
                    no_auto
                    + '\n[[test]]\nname = "contract"\npath = "tests/contract.rs"\nrequired-features = ["opt"]\n',
                    "required-features",
                ),
            )
            for label, content, expected_hint in bad_variants:
                with self.subTest(case=label):
                    pkg_manifest.write_text(content, encoding="utf-8", newline="\n")
                    c_errs = check_required_rust_test_target_manifest(temp_repo, CONTRACT_SPEC)
                    self.assertTrue(any(expected_hint in e for e in c_errs), c_errs)

            # 4. Also verify label-catalog::ownership & text-and-collections under autotests = false
            pkg_manifest.write_text(orig, encoding="utf-8", newline="\n")
            lc_manifest = temp_repo / "examples/label-catalog/Cargo.toml"
            lc_orig = lc_manifest.read_text(encoding="utf-8")
            lc_no_auto = lc_orig.replace("publish = false\n", "publish = false\nautotests = false\n")
            lc_manifest.write_text(lc_no_auto, encoding="utf-8", newline="\n")
            _, lc_errs = check_workspace_and_toolchain_config(temp_repo)
            self.assertTrue(any("autotests = false" in e and "'ownership'" in e for e in lc_errs), lc_errs)
            self.assertTrue(
                any("autotests = false" in e and "'text-and-collections'" in e for e in lc_errs), lc_errs
            )

            lc_manifest.write_text(
                lc_no_auto
                + '\n[[test]]\nname = "ownership"\npath = "tests/ownership.rs"\n'
                + '\n[[test]]\nname = "text-and-collections"\npath = "tests/text-and-collections.rs"\n',
                encoding="utf-8",
                newline="\n",
            )
            _, lc_explicit_errs = check_workspace_and_toolchain_config(temp_repo)
            self.assertEqual(lc_explicit_errs, [])

            # 5. Also verify quota-ledger::numeric-conversion & numeric-overflow under autotests = false
            lc_manifest.write_text(lc_orig, encoding="utf-8", newline="\n")
            ql_manifest = temp_repo / "examples/quota-ledger/Cargo.toml"
            ql_orig = ql_manifest.read_text(encoding="utf-8")
            ql_no_auto = ql_orig.replace("publish = false\n", "publish = false\nautotests = false\n")
            ql_manifest.write_text(ql_no_auto, encoding="utf-8", newline="\n")
            _, ql_errs = check_workspace_and_toolchain_config(temp_repo)
            self.assertTrue(
                any("autotests = false" in e and "'numeric-conversion'" in e for e in ql_errs),
                ql_errs,
            )
            self.assertTrue(
                any("autotests = false" in e and "'numeric-overflow'" in e for e in ql_errs),
                ql_errs,
            )
            ql_manifest.write_text(
                ql_no_auto
                + '\n[[test]]\nname = "numeric-conversion"\npath = "tests/numeric-conversion.rs"\n'
                + '\n[[test]]\nname = "numeric-overflow"\npath = "tests/numeric-overflow.rs"\n',
                encoding="utf-8",
                newline="\n",
            )
            _, ql_explicit_errs = check_workspace_and_toolchain_config(temp_repo)
            self.assertEqual(ql_explicit_errs, [])

            # 6. Also verify state-gate::concurrency under autotests = false
            ql_manifest.write_text(ql_orig, encoding="utf-8", newline="\n")
            sg_manifest = temp_repo / "examples/state-gate/Cargo.toml"
            sg_orig = sg_manifest.read_text(encoding="utf-8")
            sg_no_auto = sg_orig.replace("publish = false\n", "publish = false\nautotests = false\n")
            sg_manifest.write_text(sg_no_auto, encoding="utf-8", newline="\n")
            _, sg_errs = check_workspace_and_toolchain_config(temp_repo)
            self.assertTrue(any("autotests = false" in e and "'concurrency'" in e for e in sg_errs), sg_errs)
            sg_manifest.write_text(
                sg_no_auto + '\n[[test]]\nname = "concurrency"\npath = "tests/concurrency.rs"\n',
                encoding="utf-8",
                newline="\n",
            )
            _, sg_explicit_errs = check_workspace_and_toolchain_config(temp_repo)
            self.assertEqual(sg_explicit_errs, [])


class TestLibtestOutputEvaluation(unittest.TestCase):
    def test_accepts_normal_partial_ignore_extra_tests_and_crlf_lf(self) -> None:
        cases = (
            (
                "normal_lf",
                CONTRACT_SPEC,
                "\nrunning 6 tests\n"
                + "".join(f"test case_{i} ... ok\n" for i in range(6))
                + "\ntest result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n\n",
                "    Finished `test` profile\n     Running tests/contract.rs (target/debug/deps/contract-abc)\n",
                False,
                6,
                0,
            ),
            (
                "windows_crlf_with_partial_ignore",
                CLI_SPEC,
                "\r\nrunning 4 tests\r\n"
                "test cli_a ... ok\r\n"
                "test cli_b ... ok\r\n"
                "test cli_c ... ok\r\n"
                "test cli_d ... ignored, platform gate\r\n"
                "\r\ntest result: ok. 3 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out; finished in 0.12s\r\n",
                "    Finished `test` profile\r\n     Running tests\\cli.rs (target\\debug\\deps\\cli-xyz.exe)\r\n",
                True,
                3,
                1,
            ),
            (
                "extra_new_tests_no_hardcoded_count",
                CONTRACT_SPEC,
                "\nrunning 12 tests\n"
                + "".join(f"test added_case_{i} ... ok\n" for i in range(12))
                + "\ntest result: ok. 12 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s\n",
                "     Running tests/contract.rs (target/debug/deps/contract-123)\n",
                False,
                12,
                0,
            ),
        )
        for label, spec, stdout, stderr, ci, exp_passed, exp_ignored in cases:
            with self.subTest(case=label):
                rep = evaluate_libtest_target_output(
                    toolchain="1.100.1",
                    spec=spec,
                    returncode=0,
                    stdout=stdout,
                    stderr=stderr,
                    case_insensitive=ci,
                )
                self.assertTrue(rep.passed, rep.summary)
                self.assertEqual(rep.passed_count, exp_passed)
                self.assertEqual(rep.ignored_count, exp_ignored)
                self.assertEqual(rep.failed_count, 0)

    def test_rejects_zero_all_ignored_failed_nonzero_missing_contradictory_and_wrong_target(self) -> None:
        valid_stderr = "     Running tests/contract.rs (target/debug/deps/contract-abc)\n"
        bad_cases = (
            (
                "zero_tests",
                CONTRACT_SPEC,
                0,
                "\nrunning 0 tests\n\ntest result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n",
                valid_stderr,
                "executed 0 tests",
            ),
            (
                "all_ignored",
                CLI_SPEC,
                0,
                "\nrunning 4 tests\n"
                "test a ... ignored\ntest b ... ignored\ntest c ... ignored\ntest d ... ignored\n"
                "\ntest result: ok. 0 passed; 0 failed; 4 ignored; 0 measured; 0 filtered out; finished in 0.00s\n",
                "     Running tests/cli.rs (target/debug/deps/cli-abc)\n",
                "all 4 test(s) ignored",
            ),
            (
                "real_test_failure",
                CONTRACT_SPEC,
                101,
                "\nrunning 2 tests\ntest a ... ok\ntest b ... FAILED\n\nfailures:\n    b\n\n"
                "test result: FAILED. 1 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n",
                valid_stderr,
                "1 test(s) failed",
            ),
            (
                "nonzero_exit_despite_ok_stdout",
                CONTRACT_SPEC,
                101,
                "\nrunning 1 test\ntest a ... ok\n\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n",
                valid_stderr,
                "non-zero status 101",
            ),
            (
                "missing_test_result_summary",
                CONTRACT_SPEC,
                0,
                "\nrunning 2 tests\ntest a ... ok\ntest b ... ok\n",
                valid_stderr,
                "Expected exactly 1 libtest 'test result:'",
            ),
            (
                "contradictory_running_vs_summary",
                CONTRACT_SPEC,
                0,
                "\nrunning 6 tests\ntest a ... ok\ntest b ... ok\n\n"
                "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n",
                valid_stderr,
                "Contradictory libtest counts",
            ),
            (
                "spoofed_summary_without_per_test_lines",
                CONTRACT_SPEC,
                0,
                "\nrunning 2 tests\n\ntest result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n",
                valid_stderr,
                "Per-test lines",
            ),
            (
                "unrelated_running_target_banner",
                CONTRACT_SPEC,
                0,
                "\nrunning 3 tests\ntest u1 ... ok\ntest u2 ... ok\ntest u3 ... ok\n\n"
                "test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n",
                "     Running unittests src/lib.rs (target/debug/deps/retry_config-abc)\n",
                "unexpected target",
            ),
            (
                "missing_cargo_running_banner",
                CONTRACT_SPEC,
                0,
                "\nrunning 1 test\ntest a ... ok\n\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n",
                "    Finished `test` profile\n",
                "missing 'Running",
            ),
            (
                "filtered_out_nonzero",
                CONTRACT_SPEC,
                0,
                "\nrunning 1 test\ntest a ... ok\n\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 5 filtered out; finished in 0.00s\n",
                valid_stderr,
                "filtered_out=5",
            ),
        )
        for label, spec, rc, stdout, stderr, expected_substr in bad_cases:
            with self.subTest(case=label):
                rep = evaluate_libtest_target_output(
                    toolchain="1.100.1",
                    spec=spec,
                    returncode=rc,
                    stdout=stdout,
                    stderr=stderr,
                    case_insensitive=False,
                )
                self.assertFalse(rep.passed, f"Case {label} unexpectedly passed: {rep.summary}")
                self.assertTrue(
                    any(expected_substr in p for p in rep.problems),
                    f"Case {label}: expected {expected_substr!r} in {rep.problems}",
                )

    def test_runner_schedule_matrix_aligns_with_static_workspace_capabilities(self) -> None:
        # P3-FIX-01 regression: scheduled runner matrix MUST match static `--workspace` capability matrix 1:1.
        scheduled = scheduled_required_rust_test_runs()
        release_targets = [spec.target_name for spec, is_rel in scheduled if is_rel]
        self.assertEqual(release_targets, ["numeric-conversion", "numeric-overflow"])

        static_caps = _scheduled_workspace_rust_test_capabilities(REPO_ROOT)
        expected_caps = frozenset(
            spec.capability_for_profile(release_mode=is_rel) for spec, is_rel in scheduled
        )
        self.assertEqual(static_caps, expected_caps)
        for non_release_spec in (CONTRACT_SPEC, CLI_SPEC, OWNERSHIP_SPEC, TEXT_COLLECTION_SPEC, CONCURRENCY_SPEC):
            self.assertFalse(non_release_spec.verify_release)
            self.assertNotIn(non_release_spec.capability_for_profile(release_mode=True), static_caps)

    def test_real_toolchains_execute_all_required_integration_targets(self) -> None:
        self.assertEqual(
            CONVERSION_SPEC.capability, "rust_numeric_conversion_debug_tests"
        )
        self.assertTrue(CONVERSION_SPEC.verify_release)
        self.assertEqual(
            CONVERSION_SPEC.release_capability, "rust_numeric_conversion_release_tests"
        )
        self.assertEqual(
            OVERFLOW_SPEC.capability, "rust_numeric_overflow_debug_tests"
        )
        self.assertTrue(OVERFLOW_SPEC.verify_release)
        self.assertEqual(
            OVERFLOW_SPEC.release_capability, "rust_numeric_overflow_release_tests"
        )
        scheduled = scheduled_required_rust_test_runs()
        for tc in (EXPECTED_DEV_TOOLCHAIN, EXPECTED_MSRV_TOOLCHAIN):
            with self.subTest(toolchain=tc):
                results = run_required_rust_test_targets(REPO_ROOT, toolchain=tc)
                self.assertEqual(len(results), len(scheduled))
                seen_labels = [r.label for r in results]
                self.assertTrue(any("label-catalog::ownership" in lbl for lbl in seen_labels), seen_labels)
                self.assertTrue(
                    any("label-catalog::text-and-collections" in lbl for lbl in seen_labels), seen_labels
                )
                self.assertTrue(any("state-gate::concurrency" in lbl for lbl in seen_labels), seen_labels)
                self.assertTrue(
                    any("quota-ledger::numeric-conversion [release]" in lbl for lbl in seen_labels),
                    seen_labels,
                )
                self.assertTrue(
                    any("quota-ledger::numeric-overflow [release]" in lbl for lbl in seen_labels),
                    seen_labels,
                )
                for non_release_lbl in (
                    "retry-config::contract [release]",
                    "retry-config::cli [release]",
                    "label-catalog::ownership [release]",
                    "label-catalog::text-and-collections [release]",
                    "state-gate::concurrency [release]",
                ):
                    self.assertFalse(
                        any(non_release_lbl in lbl for lbl in seen_labels),
                        f"Unexpected release execution for non-release target: {non_release_lbl}",
                    )
                for res in results:
                    self.assertTrue(res.passed, f"{tc} {res.label}: {res.summary}")
                    self.assertEqual(res.returncode, 0)
                    self.assertIn("failed=0", res.summary)
                    self.assertNotIn("passed=0", res.summary)

    def test_targeted_rust_tests_normalize_cargo_term_env_without_mutating_caller_environ(self) -> None:
        # Regression test for R4-02: hostile parent Cargo terminal settings must be
        # overridden ONLY in the targeted test subprocess, leaving os.environ intact.
        hostile_env = {
            "CARGO_TERM_COLOR": "always",
            "CARGO_TERM_QUIET": "true",
            "CARGO_TERM_VERBOSE": "true",
        }
        with mock.patch.dict(os.environ, hostile_env, clear=False):
            before_snapshot = {k: os.environ.get(k) for k in hostile_env}
            results = run_required_rust_test_targets(
                REPO_ROOT,
                toolchain=EXPECTED_DEV_TOOLCHAIN,
                targets=(CONTRACT_SPEC,),
            )
            after_snapshot = {k: os.environ.get(k) for k in hostile_env}

        self.assertEqual(before_snapshot, hostile_env)
        self.assertEqual(after_snapshot, hostile_env, "Caller os.environ must not be mutated")
        self.assertEqual(len(results), 1)
        res = results[0]
        self.assertTrue(res.passed, res.summary)
        # Confirm Cargo --color never precedes `--` and libtest flags follow `--`.
        sep_idx = res.command.index("--")
        self.assertEqual(res.command[sep_idx - 6 : sep_idx - 4], ("--color", "never"))
        self.assertIn("--format=pretty", res.command[sep_idx + 1 :])
        self.assertIn("--color=never", res.command[sep_idx + 1 :])
        self.assertEqual(
            REQUIRED_TEST_CARGO_ENV,
            {
                "CARGO_TERM_COLOR": "never",
                "CARGO_TERM_QUIET": "false",
                "CARGO_TERM_VERBOSE": "false",
            },
        )

    def test_numeric_overflow_respects_independent_overflow_checks_overrides(self) -> None:
        # Verifies BOTH independent Cargo profile overrides in an isolated temp workspace:
        # (a) debug-assertions=true, overflow-checks=false -> no false failure;
        # (b) debug-assertions=false, overflow-checks=true -> shift panic checks genuinely execute
        #     (proven by passing on unmodified code AND failing when a shift is mutated to in-range).
        with tempfile.TemporaryDirectory() as tmp:
            temp_ws = Path(tmp) / "ws"
            temp_ws.mkdir()
            _copy_minimal_workspace(temp_ws)

            override_matrix = (
                (
                    "da_true_oc_false",
                    [],
                    {
                        **REQUIRED_TEST_CARGO_ENV,
                        "CARGO_PROFILE_TEST_DEBUG_ASSERTIONS": "true",
                        "CARGO_PROFILE_TEST_OVERFLOW_CHECKS": "false",
                    },
                ),
                (
                    "da_false_oc_true_release",
                    ["--release"],
                    {
                        **REQUIRED_TEST_CARGO_ENV,
                        "CARGO_PROFILE_RELEASE_DEBUG_ASSERTIONS": "false",
                        "CARGO_PROFILE_RELEASE_OVERFLOW_CHECKS": "true",
                    },
                ),
            )

            for tc in (EXPECTED_DEV_TOOLCHAIN, EXPECTED_MSRV_TOOLCHAIN):
                for label, extra_args, extra_env in override_matrix:
                    with self.subTest(toolchain=tc, override=label):
                        cmd = [
                            "cargo",
                            f"+{tc}",
                            "test",
                            "--locked",
                            *extra_args,
                            "--color",
                            "never",
                            "-p",
                            OVERFLOW_SPEC.package,
                            "--test",
                            OVERFLOW_SPEC.target_name,
                            "--",
                            "--format=pretty",
                            "--color=never",
                        ]
                        raw = run_cmd(f"override {label} (+{tc})", cmd, temp_ws, extra_env=extra_env)
                        rep = evaluate_libtest_target_output(
                            toolchain=tc,
                            spec=OVERFLOW_SPEC,
                            returncode=raw.returncode,
                            stdout=raw.stdout,
                            stderr=raw.stderr,
                            require_running_banner=True,
                        )
                        self.assertTrue(rep.passed, f"{tc} {label}: {rep.summary}\n{raw.stdout}\n{raw.stderr}")

            # Mutation proof: under debug-assertions=false + overflow-checks=true, mutating one
            # shift overflow into a valid in-range shift MUST fail, proving zero coverage gap.
            test_path = temp_ws / OVERFLOW_SPEC.rel_src_path
            orig_src = test_path.read_text(encoding="utf-8")
            mutated_src = orig_src.replace(
                "black_box(1u32) << black_box(32u32)",
                "black_box(1u32) << black_box(4u32)",
                1,
            )
            self.assertNotEqual(mutated_src, orig_src)
            test_path.write_text(mutated_src, encoding="utf-8", newline="\n")

            for tc in (EXPECTED_DEV_TOOLCHAIN, EXPECTED_MSRV_TOOLCHAIN):
                with self.subTest(toolchain=tc, mutation="da_false_oc_true_catches_non_panicking_shift"):
                    cmd = [
                        "cargo",
                        f"+{tc}",
                        "test",
                        "--locked",
                        "--release",
                        "--color",
                        "never",
                        "-p",
                        OVERFLOW_SPEC.package,
                        "--test",
                        OVERFLOW_SPEC.target_name,
                        "plain_shift_overflow_follows_effective_overflow_checks_without_assuming_debug_assertions",
                        "--",
                        "--exact",
                        "--color=never",
                    ]
                    raw = run_cmd(
                        f"override mutation (+{tc})",
                        cmd,
                        temp_ws,
                        expected_exit=101,
                        extra_env={
                            **REQUIRED_TEST_CARGO_ENV,
                            "CARGO_PROFILE_RELEASE_DEBUG_ASSERTIONS": "false",
                            "CARGO_PROFILE_RELEASE_OVERFLOW_CHECKS": "true",
                        },
                    )
                    self.assertNotEqual(raw.returncode, 0)
                    self.assertIn("left_shift_ge_bit_width", raw.stdout)


if __name__ == "__main__":
    unittest.main()
