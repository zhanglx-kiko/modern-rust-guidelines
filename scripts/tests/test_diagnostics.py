"""Unit, mutation, deep-path, and real-toolchain regression tests for diagnostics & semantic contracts."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.verify_lib import EXPECTED_DEV_TOOLCHAIN, FIXTURE_PACKAGE_SPECS, REQUIRED_WORKSPACE_MEMBERS
from scripts.verify_lib.diagnostics import (
    DiagnosticVerificationError,
    ExpectedTarget,
    _run_subprocess,
    cleanup_owned_dir,
    evaluate_expected_failure,
    evaluate_expected_success,
    evaluate_semantic_contract_report,
    find_unique_marker_line,
    normalize_rel_path,
    paths_equal,
    run_diagnostic_suite,
)
from scripts.verify_lib.repo_checks import check_workspace_and_toolchain_config


def _make_artifact(
    *,
    package_id: str,
    manifest_path: str,
    target_name: str,
    target_src_path: str,
    target_kind: str = "lib",
    profile_test: bool = False,
    fresh: bool = False,
) -> str:
    payload = {
        "reason": "compiler-artifact",
        "package_id": package_id,
        "manifest_path": manifest_path,
        "target": {
            "kind": [target_kind],
            "crate_types": [target_kind],
            "name": target_name,
            "src_path": target_src_path,
        },
        "profile": {"test": profile_test},
        "fresh": fresh,
    }
    return json.dumps(payload)


def _make_compiler_message(
    *,
    package_id: str,
    manifest_path: str | None,
    target_name: str,
    target_src_path: str | None,
    level: str,
    code: str | None,
    message: str,
    spans: list[dict[str, object]],
    target_kind: str = "lib",
) -> str:
    target: dict[str, object] = {"kind": [target_kind], "name": target_name}
    if target_src_path is not None:
        target["src_path"] = target_src_path
    payload: dict[str, object] = {
        "reason": "compiler-message",
        "package_id": package_id,
        "target": target,
        "message": {
            "level": level,
            "code": {"code": code} if code is not None else None,
            "message": message,
            "spans": spans,
        },
    }
    if manifest_path is not None:
        payload["manifest_path"] = manifest_path
    return json.dumps(payload)


def _make_span(file_name: str, line: int, *, is_primary: bool = True) -> dict[str, object]:
    return {
        "file_name": file_name,
        "line_start": line,
        "line_end": line,
        "column_start": 5,
        "column_end": 18,
        "is_primary": is_primary,
    }


def _build_stream(*lines: str, build_success: bool | None = False) -> str:
    out = list(lines)
    if build_success is not None:
        out.append(json.dumps({"reason": "build-finished", "success": build_success}))
    return "\n".join(out)


def _valid_semantic_report() -> dict[str, object]:
    return {
        "compliant": {
            "subject": "compliant_retry_config",
            "initial_state": 3,
            "initial_passed": True,
            "all_passed": True,
            "steps": [
                {
                    "step": "reject_abc_from_initial",
                    "input": "abc",
                    "expected_result": "Err(InvalidFormat)",
                    "actual_result": "Err(InvalidFormat)",
                    "expected_state": 3,
                    "actual_state": 3,
                    "passed": True,
                },
                {
                    "step": "update_valid_5",
                    "input": "5",
                    "expected_result": "Ok(5)",
                    "actual_result": "Ok(5)",
                    "expected_state": 5,
                    "actual_state": 5,
                    "passed": True,
                },
                {
                    "step": "reject_abc_preserves_5",
                    "input": "abc",
                    "expected_result": "Err(InvalidFormat)",
                    "actual_result": "Err(InvalidFormat)",
                    "expected_state": 5,
                    "actual_state": 5,
                    "passed": True,
                },
                {
                    "step": "update_explicit_zero",
                    "input": "0",
                    "expected_result": "Ok(0)",
                    "actual_result": "Ok(0)",
                    "expected_state": 0,
                    "actual_state": 0,
                    "passed": True,
                },
                {
                    "step": "reject_11_preserves_0",
                    "input": "11",
                    "expected_result": "Err(OutOfRange)",
                    "actual_result": "Err(OutOfRange)",
                    "expected_state": 0,
                    "actual_state": 0,
                    "passed": True,
                },
                {
                    "step": "update_leading_zeros_10",
                    "input": "00010",
                    "expected_result": "Ok(10)",
                    "actual_result": "Ok(10)",
                    "expected_state": 10,
                    "actual_state": 10,
                    "passed": True,
                },
            ],
        },
        "broken": {
            "subject": "bad_default_fallback",
            "initial_state": 3,
            "initial_passed": True,
            "all_passed": False,
            "steps": [
                {
                    "step": "reject_abc_from_initial",
                    "input": "abc",
                    "expected_result": "Err(InvalidFormat)",
                    "actual_result": "Ok(0)",
                    "expected_state": 3,
                    "actual_state": 0,
                    "passed": False,
                },
                {
                    "step": "update_valid_5",
                    "input": "5",
                    "expected_result": "Ok(5)",
                    "actual_result": "Ok(5)",
                    "expected_state": 5,
                    "actual_state": 5,
                    "passed": True,
                },
                {
                    "step": "reject_abc_preserves_5",
                    "input": "abc",
                    "expected_result": "Err(InvalidFormat)",
                    "actual_result": "Ok(0)",
                    "expected_state": 5,
                    "actual_state": 0,
                    "passed": False,
                },
                {
                    "step": "update_explicit_zero",
                    "input": "0",
                    "expected_result": "Ok(0)",
                    "actual_result": "Ok(0)",
                    "expected_state": 0,
                    "actual_state": 0,
                    "passed": True,
                },
                {
                    "step": "reject_11_preserves_0",
                    "input": "11",
                    "expected_result": "Err(OutOfRange)",
                    "actual_result": "Ok(0)",
                    "expected_state": 0,
                    "actual_state": 0,
                    "passed": False,
                },
                {
                    "step": "update_leading_zeros_10",
                    "input": "00010",
                    "expected_result": "Ok(10)",
                    "actual_result": "Ok(10)",
                    "expected_state": 10,
                    "actual_state": 10,
                    "passed": True,
                },
            ],
        },
    }


class TestDiagnosticSuccessIdentity(unittest.TestCase):
    def test_accepts_exact_target_artifact_and_extra_dependency_artifact(self) -> None:
        dep_art = _make_artifact(
            package_id="path+file:///ws/examples/retry-config#retry-config@0.1.0",
            manifest_path="/ws/examples/retry-config/Cargo.toml",
            target_name="retry_config",
            target_src_path="/ws/examples/retry-config/src/lib.rs",
            fresh=True,
        )
        main_art = _make_artifact(
            package_id="path+file:///ws/p#fixture-ok-borrow-read@0.1.0",
            manifest_path="/ws/p/Cargo.toml",
            target_name="fixture_ok_borrow_read",
            target_src_path="/ws/p/src/lib.rs",
            fresh=True,
        )
        ok, detail = evaluate_expected_success(
            returncode=0,
            stdout=_build_stream(dep_art, main_art, build_success=True),
            stderr="",
            expected_package="fixture-ok-borrow-read",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_targets=(
                ExpectedTarget(
                    name="fixture_ok_borrow_read",
                    kind="lib",
                    src_path="/ws/p/src/lib.rs",
                ),
            ),
            case_insensitive=False,
        )
        self.assertTrue(ok, detail)

    def test_rejects_empty_json_object_and_build_finished_only(self) -> None:
        targets = (
            ExpectedTarget(name="fixture_ok_borrow_read", kind="lib", src_path="/ws/p/src/lib.rs"),
        )
        ok_empty_obj, detail_empty = evaluate_expected_success(
            returncode=0,
            stdout="{}\n",
            stderr="",
            expected_package="fixture-ok-borrow-read",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_targets=targets,
        )
        self.assertFalse(ok_empty_obj)
        self.assertIn("reason", detail_empty)

        ok_bf_only, detail_bf = evaluate_expected_success(
            returncode=0,
            stdout=json.dumps({"reason": "build-finished", "success": True}),
            stderr="",
            expected_package="fixture-ok-borrow-read",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_targets=targets,
        )
        self.assertFalse(ok_bf_only)
        self.assertIn("Missing required compiler-artifact", detail_bf)

    def test_rejects_wrong_package_manifest_target_kind_and_src_path_on_success(self) -> None:
        base_targets = (
            ExpectedTarget(name="fixture_ok_borrow_read", kind="lib", src_path="/ws/p/src/lib.rs"),
        )
        # Wrong package
        ok_pkg, _ = evaluate_expected_success(
            returncode=0,
            stdout=_build_stream(
                _make_artifact(
                    package_id="path+file:///ws/p#different-package@0.1.0",
                    manifest_path="/ws/p/Cargo.toml",
                    target_name="fixture_ok_borrow_read",
                    target_src_path="/ws/p/src/lib.rs",
                ),
                build_success=True,
            ),
            stderr="",
            expected_package="fixture-ok-borrow-read",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_targets=base_targets,
            case_insensitive=False,
        )
        self.assertFalse(ok_pkg)

        # Same package name, wrong manifest directory
        ok_manifest, _ = evaluate_expected_success(
            returncode=0,
            stdout=_build_stream(
                _make_artifact(
                    package_id="path+file:///other/p#fixture-ok-borrow-read@0.1.0",
                    manifest_path="/other/p/Cargo.toml",
                    target_name="fixture_ok_borrow_read",
                    target_src_path="/ws/p/src/lib.rs",
                ),
                build_success=True,
            ),
            stderr="",
            expected_package="fixture-ok-borrow-read",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_targets=base_targets,
            case_insensitive=False,
        )
        self.assertFalse(ok_manifest)

        # Wrong target name
        ok_tname, _ = evaluate_expected_success(
            returncode=0,
            stdout=_build_stream(
                _make_artifact(
                    package_id="path+file:///ws/p#fixture-ok-borrow-read@0.1.0",
                    manifest_path="/ws/p/Cargo.toml",
                    target_name="different_target",
                    target_src_path="/ws/p/src/lib.rs",
                ),
                build_success=True,
            ),
            stderr="",
            expected_package="fixture-ok-borrow-read",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_targets=base_targets,
            case_insensitive=False,
        )
        self.assertFalse(ok_tname)

        # Wrong target kind
        ok_kind, _ = evaluate_expected_success(
            returncode=0,
            stdout=_build_stream(
                _make_artifact(
                    package_id="path+file:///ws/p#fixture-ok-borrow-read@0.1.0",
                    manifest_path="/ws/p/Cargo.toml",
                    target_name="fixture_ok_borrow_read",
                    target_src_path="/ws/p/src/lib.rs",
                    target_kind="bin",
                ),
                build_success=True,
            ),
            stderr="",
            expected_package="fixture-ok-borrow-read",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_targets=base_targets,
            case_insensitive=False,
        )
        self.assertFalse(ok_kind)

        # Swapped [lib] path -> src/other.rs
        ok_src, _ = evaluate_expected_success(
            returncode=0,
            stdout=_build_stream(
                _make_artifact(
                    package_id="path+file:///ws/p#fixture-ok-borrow-read@0.1.0",
                    manifest_path="/ws/p/Cargo.toml",
                    target_name="fixture_ok_borrow_read",
                    target_src_path="/ws/p/src/other.rs",
                ),
                build_success=True,
            ),
            stderr="",
            expected_package="fixture-ok-borrow-read",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_targets=base_targets,
            case_insensitive=False,
        )
        self.assertFalse(ok_src)

    def test_rejects_missing_or_duplicate_build_finished_on_success(self) -> None:
        art = _make_artifact(
            package_id="path+file:///ws/p#fixture-ok-borrow-read@0.1.0",
            manifest_path="/ws/p/Cargo.toml",
            target_name="fixture_ok_borrow_read",
            target_src_path="/ws/p/src/lib.rs",
        )
        targets = (
            ExpectedTarget(name="fixture_ok_borrow_read", kind="lib", src_path="/ws/p/src/lib.rs"),
        )

        ok_missing, detail_missing = evaluate_expected_success(
            returncode=0,
            stdout=_build_stream(art, build_success=None),
            stderr="",
            expected_package="fixture-ok-borrow-read",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_targets=targets,
            case_insensitive=False,
        )
        self.assertFalse(ok_missing)
        self.assertIn("Missing build-finished", detail_missing)

        dup_stream = "\n".join(
            [
                art,
                json.dumps({"reason": "build-finished", "success": True}),
                json.dumps({"reason": "build-finished", "success": False}),
            ]
        )
        ok_dup, detail_dup = evaluate_expected_success(
            returncode=0,
            stdout=dup_stream,
            stderr="",
            expected_package="fixture-ok-borrow-read",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_targets=targets,
            case_insensitive=False,
        )
        self.assertFalse(ok_dup)
        self.assertIn("Expected exactly 1 build-finished", detail_dup)

    def test_enforces_build_finished_event_ordering_for_success_and_build_scripts(self) -> None:
        dep_art = _make_artifact(
            package_id="path+file:///ws/dep#dep-crate@0.1.0",
            manifest_path="/ws/dep/Cargo.toml",
            target_name="dep_crate",
            target_src_path="/ws/dep/src/lib.rs",
            fresh=True,
        )
        main_art = _make_artifact(
            package_id="path+file:///ws/p#fixture-ok-borrow-read@0.1.0",
            manifest_path="/ws/p/Cargo.toml",
            target_name="fixture_ok_borrow_read",
            target_src_path="/ws/p/src/lib.rs",
        )
        build_script_evt = json.dumps(
            {"reason": "build-script-executed", "package_id": "path+file:///ws/dep#dep-crate@0.1.0"}
        )
        bf_true = json.dumps({"reason": "build-finished", "success": True})
        targets = (
            ExpectedTarget(name="fixture_ok_borrow_read", kind="lib", src_path="/ws/p/src/lib.rs"),
        )

        # Normal valid order: build-script-executed -> dep artifact -> main artifact -> build-finished
        ok_valid, detail_valid = evaluate_expected_success(
            returncode=0,
            stdout="\n".join([build_script_evt, dep_art, main_art, bf_true]),
            stderr="",
            expected_package="fixture-ok-borrow-read",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_targets=targets,
            case_insensitive=False,
        )
        self.assertTrue(ok_valid, detail_valid)

        # Group A (R2-04): build-finished BEFORE compiler-artifact must be rejected
        ok_a, detail_a = evaluate_expected_success(
            returncode=0,
            stdout="\n".join([bf_true, main_art]),
            stderr="",
            expected_package="fixture-ok-borrow-read",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_targets=targets,
            case_insensitive=False,
        )
        self.assertFalse(ok_a)
        self.assertIn("Invalid Cargo build event order", detail_a)
        self.assertIn("compiler-artifact", detail_a)

        # Trailing artifact or build-script-executed AFTER build-finished must also be rejected
        for label, trailing_evt, expected_reason in (
            ("trailing_dep_artifact", dep_art, "compiler-artifact"),
            ("trailing_build_script", build_script_evt, "build-script-executed"),
        ):
            with self.subTest(case=label):
                ok_trail, detail_trail = evaluate_expected_success(
                    returncode=0,
                    stdout="\n".join([main_art, bf_true, trailing_evt]),
                    stderr="",
                    expected_package="fixture-ok-borrow-read",
                    expected_manifest_path="/ws/p/Cargo.toml",
                    expected_targets=targets,
                    case_insensitive=False,
                )
                self.assertFalse(ok_trail)
                self.assertIn("Invalid Cargo build event order", detail_trail)
                self.assertIn(expected_reason, detail_trail)


class TestDiagnosticFailureAndPaths(unittest.TestCase):
    def _valid_e0382_msg(
        self,
        *,
        manifest_path: str = "/ws/p/Cargo.toml",
        target_src_path: str = "/ws/p/src/lib.rs",
        code: str = "E0382",
        span_file: str = "p/src/lib.rs",
        span_line: int = 10,
        spans: list[dict[str, object]] | None = None,
    ) -> str:
        return _make_compiler_message(
            package_id="path+file:///ws/p#fixture-err-move-use-after-move@0.1.0",
            manifest_path=manifest_path,
            target_name="fixture_err_move_use_after_move",
            target_src_path=target_src_path,
            level="error",
            code=code,
            message="borrow of moved value: `raw`",
            spans=spans if spans is not None else [_make_span(span_file, span_line)],
        )

    def test_accepts_exact_e0382_and_clippy_diagnostics(self) -> None:
        stream = _build_stream(
            self._valid_e0382_msg(span_file=r"p\src\lib.rs"),
            _make_compiler_message(
                package_id="path+file:///ws/p#fixture-err-move-use-after-move@0.1.0",
                manifest_path="/ws/p/Cargo.toml",
                target_name="fixture_err_move_use_after_move",
                target_src_path="/ws/p/src/lib.rs",
                level="error",
                code=None,
                message="aborting due to 1 previous error",
                spans=[],
            ),
            build_success=False,
        )
        ok, codes, unexp, detail = evaluate_expected_failure(
            returncode=101,
            stdout=stream,
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
            case_insensitive=False,
        )
        self.assertTrue(ok, detail)
        self.assertEqual(codes, ("E0382",))
        self.assertEqual(unexp, 0)

        clippy_stream = _build_stream(
            _make_compiler_message(
                package_id="path+file:///ws/p#fixture-err-unwrap-used@0.1.0",
                manifest_path="/ws/p/Cargo.toml",
                target_name="fixture_err_unwrap_used",
                target_src_path="/ws/p/src/lib.rs",
                level="error",
                code="clippy::unwrap_used",
                message="used `unwrap()` on a `Result` value",
                spans=[_make_span("p/src/lib.rs", 4)],
            ),
            build_success=False,
        )
        ok_c, codes_c, unexp_c, detail_c = evaluate_expected_failure(
            returncode=101,
            stdout=clippy_stream,
            stderr="",
            expected_package="fixture-err-unwrap-used",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_unwrap_used",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=4,
            expected_code="clippy::unwrap_used",
            case_insensitive=False,
        )
        self.assertTrue(ok_c, detail_c)
        self.assertEqual(codes_c, ("clippy::unwrap_used",))
        self.assertEqual(unexp_c, 0)

    def test_accepts_and_distinguishes_new_ownership_error_codes_e0502_e0515_e0597(self) -> None:
        ownership_cases = (
            ("fixture-err-conflicting-borrow", "fixture_err_conflicting_borrow", 5, "E0502", "E0499"),
            ("fixture-err-return-local-reference", "fixture_err_return_local_reference", 5, "E0515", "E0597"),
            ("fixture-err-overconstrained-key-lifetime", "fixture_err_overconstrained_key_lifetime", 33, "E0597", "E0515"),
        )
        for pkg, target, line_no, expected_code, wrong_code in ownership_cases:
            with self.subTest(code=expected_code):
                good_stream = _build_stream(
                    _make_compiler_message(
                        package_id=f"path+file:///ws/p#{pkg}@0.1.0",
                        manifest_path="/ws/p/Cargo.toml",
                        target_name=target,
                        target_src_path="/ws/p/src/lib.rs",
                        level="error",
                        code=expected_code,
                        message="expected ownership diagnostic",
                        spans=[_make_span("p/src/lib.rs", line_no)],
                    ),
                    build_success=False,
                )
                ok, codes, unexp, detail = evaluate_expected_failure(
                    returncode=101,
                    stdout=good_stream,
                    stderr="",
                    expected_package=pkg,
                    expected_manifest_path="/ws/p/Cargo.toml",
                    expected_target=target,
                    expected_target_src_path="/ws/p/src/lib.rs",
                    expected_file="p/src/lib.rs",
                    expected_line=line_no,
                    expected_code=expected_code,
                    case_insensitive=False,
                )
                self.assertTrue(ok, detail)
                self.assertEqual(codes, (expected_code,))
                self.assertEqual(unexp, 0)

                wrong_stream = _build_stream(
                    _make_compiler_message(
                        package_id=f"path+file:///ws/p#{pkg}@0.1.0",
                        manifest_path="/ws/p/Cargo.toml",
                        target_name=target,
                        target_src_path="/ws/p/src/lib.rs",
                        level="error",
                        code=wrong_code,
                        message="wrong ownership diagnostic",
                        spans=[_make_span("p/src/lib.rs", line_no)],
                    ),
                    build_success=False,
                )
                ok_wrong, _, unexp_wrong, _ = evaluate_expected_failure(
                    returncode=101,
                    stdout=wrong_stream,
                    stderr="",
                    expected_package=pkg,
                    expected_manifest_path="/ws/p/Cargo.toml",
                    expected_target=target,
                    expected_target_src_path="/ws/p/src/lib.rs",
                    expected_file="p/src/lib.rs",
                    expected_line=line_no,
                    expected_code=expected_code,
                    case_insensitive=False,
                )
                self.assertFalse(ok_wrong)
                self.assertEqual(unexp_wrong, 1)

    def test_rejects_wrong_codes_files_spans_and_extra_errors(self) -> None:
        # E0308 masquerading as E0382
        ok_code, _, _, _ = evaluate_expected_failure(
            returncode=101,
            stdout=_build_stream(self._valid_e0382_msg(code="E0308"), build_success=False),
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
            case_insensitive=False,
        )
        self.assertFalse(ok_code)

        # unwrap_used vs expect_used confusion
        ok_lint, _, _, _ = evaluate_expected_failure(
            returncode=101,
            stdout=_build_stream(
                _make_compiler_message(
                    package_id="path+file:///ws/p#fixture-err-expect-used@0.1.0",
                    manifest_path="/ws/p/Cargo.toml",
                    target_name="fixture_err_expect_used",
                    target_src_path="/ws/p/src/lib.rs",
                    level="error",
                    code="clippy::expect_used",
                    message="used expect",
                    spans=[_make_span("p/src/lib.rs", 4)],
                ),
                build_success=False,
            ),
            stderr="",
            expected_package="fixture-err-expect-used",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_expect_used",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=4,
            expected_code="clippy::unwrap_used",
            case_insensitive=False,
        )
        self.assertFalse(ok_lint)

        # Wrong file with matching suffix
        ok_file, _, _, _ = evaluate_expected_failure(
            returncode=101,
            stdout=_build_stream(self._valid_e0382_msg(span_file="other/p/src/lib.rs"), build_success=False),
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
            case_insensitive=False,
        )
        self.assertFalse(ok_file)

        # Secondary span on expected line, primary span on wrong line
        ok_span, _, _, _ = evaluate_expected_failure(
            returncode=101,
            stdout=_build_stream(
                self._valid_e0382_msg(
                    spans=[
                        _make_span("p/src/lib.rs", 10, is_primary=False),
                        _make_span("p/src/lib.rs", 12, is_primary=True),
                    ]
                ),
                build_success=False,
            ),
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
            case_insensitive=False,
        )
        self.assertFalse(ok_span)

        # Extra unrelated error alongside expected error
        ok_extra, codes_extra, unexp_extra, _ = evaluate_expected_failure(
            returncode=101,
            stdout=_build_stream(
                self._valid_e0382_msg(),
                self._valid_e0382_msg(code="E0425", span_line=11),
                build_success=False,
            ),
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
            case_insensitive=False,
        )
        self.assertFalse(ok_extra)
        self.assertEqual(codes_extra, ("E0382", "E0425"))
        self.assertEqual(unexp_extra, 1)

    def test_rejects_abnormal_exit_missing_or_contradictory_finish_and_wrong_manifest_or_src(self) -> None:
        valid_msg = self._valid_e0382_msg()

        # Abnormal signal exit code -9
        ok_sig, _, _, detail_sig = evaluate_expected_failure(
            returncode=-9,
            stdout=_build_stream(valid_msg, build_success=False),
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
            case_insensitive=False,
        )
        self.assertFalse(ok_sig)
        self.assertIn("non-standard exit code -9", detail_sig)

        # Missing build-finished
        ok_no_bf, _, _, detail_no_bf = evaluate_expected_failure(
            returncode=101,
            stdout=_build_stream(valid_msg, build_success=None),
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
            case_insensitive=False,
        )
        self.assertFalse(ok_no_bf)
        self.assertIn("Missing build-finished", detail_no_bf)

        # Contradictory build-finished success=True
        ok_true_bf, _, _, detail_true_bf = evaluate_expected_failure(
            returncode=101,
            stdout=_build_stream(valid_msg, build_success=True),
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
            case_insensitive=False,
        )
        self.assertFalse(ok_true_bf)
        self.assertIn("Expected build-finished success=False", detail_true_bf)

        # Duplicate build-finished events
        dup_bf = "\n".join(
            [
                valid_msg,
                json.dumps({"reason": "build-finished", "success": False}),
                json.dumps({"reason": "build-finished", "success": False}),
            ]
        )
        ok_dup_bf, _, _, _ = evaluate_expected_failure(
            returncode=101,
            stdout=dup_bf,
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
            case_insensitive=False,
        )
        self.assertFalse(ok_dup_bf)

        # Group B (R2-04): build-finished BEFORE compiler-message(s) must be rejected
        summary_msg = _make_compiler_message(
            package_id="path+file:///ws/p#fixture-err-move-use-after-move@0.1.0",
            manifest_path="/ws/p/Cargo.toml",
            target_name="fixture_err_move_use_after_move",
            target_src_path="/ws/p/src/lib.rs",
            level="error",
            code=None,
            message="aborting due to 1 previous error",
            spans=[],
        )
        reversed_failure = "\n".join(
            [
                json.dumps({"reason": "build-finished", "success": False}),
                valid_msg,
                summary_msg,
            ]
        )
        ok_rev, _, _, detail_rev = evaluate_expected_failure(
            returncode=101,
            stdout=reversed_failure,
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
            case_insensitive=False,
        )
        self.assertFalse(ok_rev)
        self.assertIn("Invalid Cargo build event order", detail_rev)
        self.assertIn("compiler-message", detail_rev)

        # Same package name, wrong manifest directory
        ok_manifest, _, _, _ = evaluate_expected_failure(
            returncode=101,
            stdout=_build_stream(
                self._valid_e0382_msg(manifest_path="/other/p/Cargo.toml"),
                build_success=False,
            ),
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
            case_insensitive=False,
        )
        self.assertFalse(ok_manifest)

        # Wrong target.src_path
        ok_src, _, _, _ = evaluate_expected_failure(
            returncode=101,
            stdout=_build_stream(
                self._valid_e0382_msg(target_src_path="/ws/p/src/other.rs"),
                build_success=False,
            ),
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
            case_insensitive=False,
        )
        self.assertFalse(ok_src)

        # Unexpected exit 0 / nonzero without primary error / invalid JSON / missing tool
        ok_zero, _, _, _ = evaluate_expected_failure(
            returncode=0,
            stdout=_build_stream(build_success=True),
            stderr="",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
        )
        self.assertFalse(ok_zero)

        ok_no_diag, _, _, _ = evaluate_expected_failure(
            returncode=101,
            stdout=_build_stream(build_success=False),
            stderr="manifest error",
            expected_package="fixture-err-move-use-after-move",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="fixture_err_move_use_after_move",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=10,
            expected_code="E0382",
        )
        self.assertFalse(ok_no_diag)

        ok_bad_json, _, _, _ = evaluate_expected_failure(
            returncode=101,
            stdout="broken json\n",
            stderr="",
            expected_package="pkg",
            expected_manifest_path="/ws/p/Cargo.toml",
            expected_target="pkg",
            expected_target_src_path="/ws/p/src/lib.rs",
            expected_file="p/src/lib.rs",
            expected_line=1,
            expected_code="E0382",
        )
        self.assertFalse(ok_bad_json)

        with self.assertRaises(DiagnosticVerificationError):
            _run_subprocess(["definitely-nonexistent-rust-tool-xyz"], cwd=REPO_ROOT)

    def test_real_workspace_paths_match_artifacts_and_spans_but_reject_siblings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ws = root / "diagnostic workspace"
            sibling = root / "diagnostic workspace sibling"
            for directory in (ws, sibling):
                (directory / "p/src").mkdir(parents=True)
                (directory / "p/Cargo.toml").touch()
                (directory / "p/src/lib.rs").touch()

            spellings = [str(ws)]
            if sys.platform == "win32":
                import ctypes

                # Some volumes do not allocate 8.3 names. Always exercise extended paths.
                buf = ctypes.create_unicode_buffer(32768)
                size = ctypes.windll.kernel32.GetShortPathNameW(str(ws), buf, len(buf))
                self.assertTrue(0 < size < len(buf))
                self.assertTrue(Path(buf.value).samefile(ws))
                spellings.extend([buf.value, "\\\\?\\" + str(ws), "\\\\?\\" + buf.value])

            for spelling in dict.fromkeys(spellings):
                with self.subTest(spelling=spelling):
                    manifest = str(Path(spelling) / "p/Cargo.toml")
                    src = str(Path(spelling) / "p/src/lib.rs")
                    artifact = _make_artifact(
                        package_id="path+file:///ws/p#fixture-ok-borrow-read@0.1.0",
                        manifest_path=manifest,
                        target_name="fixture_ok_borrow_read",
                        target_src_path=src,
                    )
                    ok, detail = evaluate_expected_success(
                        returncode=0,
                        stdout=_build_stream(artifact, build_success=True),
                        stderr="",
                        expected_package="fixture-ok-borrow-read",
                        expected_manifest_path=ws / "p/Cargo.toml",
                        expected_targets=(
                            ExpectedTarget(
                                name="fixture_ok_borrow_read",
                                kind="lib",
                                src_path=str(ws / "p/src/lib.rs"),
                            ),
                        ),
                    )
                    self.assertTrue(ok, detail)
                    self.assertTrue(paths_equal(str(ws / "p/src/lib.rs"), src))
                    self.assertFalse(paths_equal(src, sibling / "p/src/lib.rs"))
                    for span, expected in ((src, True), (str(sibling / "p/src/lib.rs"), False)):
                        msg = self._valid_e0382_msg(
                            manifest_path=manifest, target_src_path=src, span_file=span
                        )
                        matched, codes, unexpected, detail = evaluate_expected_failure(
                            returncode=101,
                            stdout=_build_stream(msg),
                            stderr="",
                            expected_package="fixture-err-move-use-after-move",
                            expected_manifest_path=ws / "p/Cargo.toml",
                            expected_target="fixture_err_move_use_after_move",
                            expected_target_src_path=ws / "p/src/lib.rs",
                            expected_file="p/src/lib.rs",
                            expected_line=10,
                            expected_code="E0382",
                            workspace_root=ws,
                        )
                        self.assertEqual(matched, expected, detail)
                        self.assertEqual(codes, ("E0382",))
                        self.assertEqual(unexpected, 0 if expected else 1)

    def test_strict_path_semantics_outside_root_and_platform_case(self) -> None:
        ws = Path("D:/work/ws")
        # Absolute path outside workspace MUST NOT be stripped to match relative path!
        outside = normalize_rel_path(
            r"D:\other\p\src\lib.rs",
            workspace_root=ws,
            case_insensitive=True,
        )
        self.assertEqual(outside, "D:/other/p/src/lib.rs")
        self.assertFalse(
            paths_equal(
                r"D:\other\p\src\lib.rs",
                "p/src/lib.rs",
                workspace_root=ws,
                case_insensitive=True,
            )
        )

        # Windows extended prefix inside workspace matches case-insensitively
        self.assertTrue(
            paths_equal(
                r"\\?\D:\WORK\ws\p\src\Lib.rs",
                "p/src/lib.rs",
                workspace_root=ws,
                case_insensitive=True,
            )
        )
        # Linux case-sensitive comparison rejects differing case
        self.assertFalse(
            paths_equal(
                "/work/ws/p/src/Lib.rs",
                "p/src/lib.rs",
                workspace_root=Path("/work/ws"),
                case_insensitive=False,
            )
        )

        # Duplicate source markers rejected
        with tempfile.TemporaryDirectory() as tmp:
            dup_file = Path(tmp) / "dup.rs"
            dup_file.write_text("// MARKER\n// MARKER\n", encoding="utf-8")
            with self.assertRaises(DiagnosticVerificationError):
                find_unique_marker_line(dup_file, "MARKER")


class TestSemanticContractVerification(unittest.TestCase):
    def test_accepts_complete_six_step_contract_report(self) -> None:
        ok, count, detail = evaluate_semantic_contract_report(_valid_semantic_report())
        self.assertTrue(ok, detail)
        self.assertEqual(count, 6)
        self.assertIn("6/6", detail)

    def test_rejects_shrunk_missing_duplicate_tampered_forged_swapped_and_fixed_broken(self) -> None:
        base = _valid_semantic_report()

        # 1. Truncate last 3 steps (only first 3 steps kept)
        shrunk = copy.deepcopy(base)
        shrunk["compliant"]["steps"] = shrunk["compliant"]["steps"][:3]
        shrunk["broken"]["steps"] = shrunk["broken"]["steps"][:3]
        ok, _, detail = evaluate_semantic_contract_report(shrunk)
        self.assertFalse(ok)
        self.assertIn("3 step(s)", detail)

        # 2. Delete a required step
        missing = copy.deepcopy(base)
        missing["compliant"]["steps"].pop(3)
        ok, _, _ = evaluate_semantic_contract_report(missing)
        self.assertFalse(ok)

        # 3. Duplicate step replacing another
        dup = copy.deepcopy(base)
        dup["compliant"]["steps"][5] = copy.deepcopy(dup["compliant"]["steps"][0])
        ok, _, detail = evaluate_semantic_contract_report(dup)
        self.assertFalse(ok)
        self.assertIn("duplicate step", detail)

        # 4. Mutate input
        bad_input = copy.deepcopy(base)
        bad_input["compliant"]["steps"][0]["input"] = "xyz"
        ok, _, detail = evaluate_semantic_contract_report(bad_input)
        self.assertFalse(ok)
        self.assertIn("input mismatch", detail)

        # 5. Mutate expected state
        bad_exp_state = copy.deepcopy(base)
        bad_exp_state["compliant"]["steps"][0]["expected_state"] = 0
        ok, _, detail = evaluate_semantic_contract_report(bad_exp_state)
        self.assertFalse(ok)
        self.assertIn("tampered expected contract", detail)

        # 6. Mutate actual result
        bad_actual = copy.deepcopy(base)
        bad_actual["broken"]["steps"][0]["actual_result"] = "Ok(3)"
        ok, _, _ = evaluate_semantic_contract_report(bad_actual)
        self.assertFalse(ok)

        # 7. Forge step passed flag
        forged_step = copy.deepcopy(base)
        forged_step["broken"]["steps"][0]["passed"] = True
        ok, _, detail = evaluate_semantic_contract_report(forged_step)
        self.assertFalse(ok)
        self.assertIn("forged passed", detail)

        # 8. Forge all_passed flag
        forged_all = copy.deepcopy(base)
        forged_all["broken"]["all_passed"] = True
        ok, _, detail = evaluate_semantic_contract_report(forged_all)
        self.assertFalse(ok)
        self.assertIn("forged all_passed", detail)

        # 9. Swap compliant and broken roles
        swapped = {
            "compliant": copy.deepcopy(base["broken"]),
            "broken": copy.deepcopy(base["compliant"]),
        }
        ok, _, _ = evaluate_semantic_contract_report(swapped)
        self.assertFalse(ok)

        # 10. Broken implementation accidentally fixed into compliant behavior
        fixed_broken = copy.deepcopy(base)
        fixed_broken["broken"] = copy.deepcopy(base["compliant"])
        fixed_broken["broken"]["subject"] = "bad_default_fallback"
        ok, _, detail = evaluate_semantic_contract_report(fixed_broken)
        self.assertFalse(ok)
        self.assertIn("expected all_passed=False", detail)


class TestRealMutationsAndDeepPathSafety(unittest.TestCase):
    def _copy_minimal_repo(self, dest: Path) -> None:
        for fname in ("Cargo.toml", "rust-toolchain.toml", "rustfmt.toml", "LICENSE"):
            shutil.copy2(REPO_ROOT / fname, dest / fname)
        for member in REQUIRED_WORKSPACE_MEMBERS:
            shutil.copytree(REPO_ROOT / member, dest / member)
        shutil.copytree(REPO_ROOT / "fixtures", dest / "fixtures")

    def test_rejects_swapped_package_and_source_in_compliant_fixture_a(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            temp_repo = Path(tmp) / "r"
            temp_repo.mkdir()
            self._copy_minimal_repo(temp_repo)

            fix_a = temp_repo / "fixtures/ownership/ok_borrow_read"
            (fix_a / "Cargo.toml").write_text(
                '[package]\nname = "different-package"\nversion = "0.1.0"\npublish = false\n'
                'edition.workspace = true\nrust-version.workspace = true\nlicense.workspace = true\n\n'
                '[lib]\npath = "src/other.rs"\n\n[lints]\nworkspace = true\n',
                encoding="utf-8",
                newline="\n",
            )
            (fix_a / "src/other.rs").write_text("pub fn noop() {}\n", encoding="utf-8", newline="\n")
            (fix_a / "src/lib.rs").write_text(
                'compile_error!("original lib.rs must not be bypassed");\n',
                encoding="utf-8",
                newline="\n",
            )

            _, cfg_errors = check_workspace_and_toolchain_config(temp_repo)
            self.assertTrue(any("different-package" in e for e in cfg_errors), cfg_errors)
            self.assertTrue(any("src/other.rs" in e for e in cfg_errors), cfg_errors)

            results, _ = run_diagnostic_suite(
                temp_repo,
                toolchain=EXPECTED_DEV_TOOLCHAIN,
                sandbox_base=Path(tmp) / "sb",
                cleanup_sandbox=True,
            )
            case_a = next(c for c in results if c.name == "A_ok_borrow_read")
            self.assertFalse(case_a.passed, "Swapped package/source in fixture A must be rejected")
            self.assertIn("Missing required compiler-artifact", case_a.details)

    def test_detects_missing_lint_inheritance_across_root_member_and_all_fixtures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base_repo = Path(tmp) / "base"
            base_repo.mkdir()
            self._copy_minimal_repo(base_repo)

            # 1. Remove root unwrap_used / expect_used one by one
            for lint_key, target_case in (
                ('unwrap_used = "deny"\n', "C_err_unwrap_used"),
                ('expect_used = "deny"\n', "D_err_expect_used"),
            ):
                mut = Path(tmp) / f"root_{target_case}"
                shutil.copytree(base_repo, mut)
                root_manifest = mut / "Cargo.toml"
                root_manifest.write_text(
                    root_manifest.read_text(encoding="utf-8").replace(lint_key, ""),
                    encoding="utf-8",
                    newline="\n",
                )
                _, errs = check_workspace_and_toolchain_config(mut)
                self.assertTrue(any(lint_key.split()[0] in e for e in errs), errs)

                case_results, _ = run_diagnostic_suite(
                    mut,
                    toolchain=EXPECTED_DEV_TOOLCHAIN,
                    sandbox_base=Path(tmp) / f"sb_{target_case}",
                    cleanup_sandbox=True,
                )
                hit = next(c for c in case_results if c.name == target_case)
                self.assertFalse(hit.passed, f"Removing {lint_key.strip()} must fail {target_case}")

            # 2. Remove [lints] workspace = true from formal members AND representative fixtures
            targets_to_strip = (
                "examples/retry-config",
                "examples/label-catalog",
                "examples/quota-ledger",
                "fixtures/ownership/ok_borrow_then_update",
                "fixtures/ownership/err_overconstrained_key_lifetime",
                "fixtures/error_handling/ok_result_propagation",
                "fixtures/semantic/bad_default_fallback",
                "fixtures/error_handling/err_unwrap_used",
                "fixtures/error_handling/err_expect_used",
            )
            for rel_dir in targets_to_strip:
                mut = Path(tmp) / ("strip_" + rel_dir.replace("/", "_"))
                shutil.copytree(base_repo, mut)
                manifest = mut / rel_dir / "Cargo.toml"
                manifest.write_text(
                    manifest.read_text(encoding="utf-8").replace("[lints]\nworkspace = true\n", ""),
                    encoding="utf-8",
                    newline="\n",
                )
                _, errs = check_workspace_and_toolchain_config(mut)
                self.assertTrue(
                    any(rel_dir in e and "workspace = true" in e for e in errs),
                    f"Expected lint inheritance error mentioning {rel_dir}, got: {errs}",
                )

            # 3. With inheritance intact, injecting .unwrap() into E and .expect() into F MUST fail real Clippy!
            mut_ef = Path(tmp) / "inject_ef"
            shutil.copytree(base_repo, mut_ef)
            e_src = mut_ef / "fixtures/error_handling/ok_result_propagation/src/lib.rs"
            e_src.write_text(
                e_src.read_text(encoding="utf-8")
                + '\npub fn bad_extra_unwrap(s: &str) -> u8 { s.parse::<u8>().unwrap() }\n',
                encoding="utf-8",
                newline="\n",
            )
            f_src = mut_ef / "fixtures/semantic/bad_default_fallback/src/lib.rs"
            f_src.write_text(
                f_src.read_text(encoding="utf-8")
                + '\npub fn bad_extra_expect(s: &str) -> u8 { s.parse::<u8>().expect("bad") }\n',
                encoding="utf-8",
                newline="\n",
            )
            ef_results, _ = run_diagnostic_suite(
                mut_ef,
                toolchain=EXPECTED_DEV_TOOLCHAIN,
                sandbox_base=Path(tmp) / "sb_ef",
                cleanup_sandbox=True,
            )
            by_name = {c.name: c for c in ef_results}
            self.assertFalse(by_name["E_ok_result_propagation"].passed)
            self.assertEqual(by_name["E_ok_result_propagation"].returncode, 101)
            self.assertIn("clippy::unwrap_used", by_name["E_ok_result_propagation"].details)
            self.assertFalse(by_name["F_semantic_bad_default_fallback"].passed)
            self.assertIn("clippy::expect_used", by_name["F_semantic_bad_default_fallback"].details)
            self.assertEqual(by_name["F_semantic_bad_default_fallback"].returncode, 101)

    def test_rejects_shrunk_three_step_semantic_contract_in_real_probe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mut = Path(tmp) / "shrunk_f"
            mut.mkdir()
            self._copy_minimal_repo(mut)
            f_lib = mut / "fixtures/semantic/bad_default_fallback/src/lib.rs"
            orig = f_lib.read_text(encoding="utf-8")
            replaced = orig.replace(
                "for (step, input, expected_result, expected_state) in scenario {",
                "for (step, input, expected_result, expected_state) in scenario.into_iter().take(3) {",
            )
            self.assertNotEqual(orig, replaced)
            f_lib.write_text(replaced, encoding="utf-8", newline="\n")

            results, _ = run_diagnostic_suite(
                mut,
                toolchain=EXPECTED_DEV_TOOLCHAIN,
                sandbox_base=Path(tmp) / "sb",
                cleanup_sandbox=True,
            )
            case_f = next(c for c in results if c.name == "F_semantic_bad_default_fallback")
            self.assertFalse(case_f.passed)
            self.assertIn("reported 3 step(s)", case_f.details)

    def test_deep_windows_path_two_runs_marker_preservation_and_failure_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Include enough depth to stress MSVC's .rlib input path even with
            # a short TEMP. Keep the workspace at this depth for both runs.
            deep_parent = (
                Path(tmp)
                / "deep_path_segment_alpha_01"
                / "deep_path_segment_beta_02"
                / "deep_path_segment_gamma_03"
                / "deep_path_segment_delta_04"
            )
            deep_parent.mkdir(parents=True, exist_ok=True)
            marker_file = deep_parent / "preexisting-marker.txt"
            marker_file.write_text("keep-me\n", encoding="utf-8")
            unrelated_dir = deep_parent / "unrelated-sibling"
            unrelated_dir.mkdir()
            (unrelated_dir / "keep.txt").write_text("do-not-delete\n", encoding="utf-8")

            # Run twice consecutively in the same deep parent directory.
            repo_target = REPO_ROOT / "target"
            prior_targets = set(repo_target.glob("v*"))
            for run_idx in range(2):
                results, semantic_report = run_diagnostic_suite(
                    REPO_ROOT,
                    toolchain=EXPECTED_DEV_TOOLCHAIN,
                    sandbox_base=deep_parent,
                    cleanup_sandbox=True,
                )
                self.assertEqual(len(results), len(FIXTURE_PACKAGE_SPECS), f"run #{run_idx + 1}")
                for case in results:
                    self.assertTrue(case.passed, f"run #{run_idx + 1} {case.name}: {case.details}")
                    self.assertEqual(case.unexpected_error_count, 0)
                self.assertTrue(semantic_report["compliant"]["all_passed"])
                self.assertFalse(semantic_report["broken"]["all_passed"])

                # No owned v* directory should remain; preexisting marker and sibling MUST remain intact.
                leftovers = [p.name for p in deep_parent.iterdir() if p.name.startswith("v")]
                self.assertEqual(leftovers, [], f"Leftover sandbox dirs after run #{run_idx + 1}")
                self.assertEqual(set(repo_target.glob("v*")), prior_targets)
                self.assertTrue(marker_file.is_file())
                self.assertEqual(marker_file.read_text(encoding="utf-8"), "keep-me\n")
                self.assertTrue((unrelated_dir / "keep.txt").is_file())

            # Intentional failure inside run_diagnostic_suite must STILL clean up owned directory
            # while preserving preexisting markers.
            bad_repo = Path(tmp) / "broken_marker_repo"
            bad_repo.mkdir()
            self._copy_minimal_repo(bad_repo)
            existing_target = bad_repo / "target/v-existing"
            existing_target.mkdir(parents=True)
            b_src = bad_repo / "fixtures/ownership/err_move_use_after_move/src/lib.rs"
            b_src.write_text("pub fn ok() {}\n", encoding="utf-8", newline="\n")
            with self.assertRaises(DiagnosticVerificationError):
                run_diagnostic_suite(
                    bad_repo,
                    toolchain=EXPECTED_DEV_TOOLCHAIN,
                    sandbox_base=deep_parent,
                    cleanup_sandbox=True,
                )
            leftovers_after_fail = [p.name for p in deep_parent.iterdir() if p.name.startswith("v")]
            self.assertEqual(leftovers_after_fail, [])
            self.assertEqual(list((bad_repo / "target").iterdir()), [existing_target])
            self.assertTrue(marker_file.is_file())

            # Cleanup failure must surface DiagnosticVerificationError with path, never silently ignored.
            owned_dir = deep_parent / "v-sim-fail"
            owned_dir.mkdir()
            with mock.patch("shutil.rmtree", side_effect=PermissionError("locked")):
                with self.assertRaises(DiagnosticVerificationError) as ctx:
                    cleanup_owned_dir(owned_dir)
                self.assertIn("v-sim-fail", str(ctx.exception))
            owned_dir.rmdir()


if __name__ == "__main__":
    unittest.main()
