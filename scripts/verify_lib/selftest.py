"""Reliable structured unittest runner that tracks per-method, per-subtest, and per-module real execution.

Rejects empty suites, import errors, fixture-level skips (`setUpModule` / `setUpClass`),
all-skipped subtests, decorator skips that prevent a required test module from executing
any real test, failures, errors, and unexpected successes, while accurately counting
partial subTest skips when at least one subTest genuinely succeeds.
"""

from __future__ import annotations

from dataclasses import dataclass
import io
from pathlib import Path
import sys
import unittest

REQUIRED_TEST_MODULES: tuple[str, ...] = (
    "test_diagnostics",
    "test_manual_and_repo",
)


@dataclass(frozen=True)
class SelfTestReport:
    discovered_tests: int
    started_tests: int
    tests_run: int
    executed_non_skipped: int
    succeeded: int
    failures: int
    errors: int
    skipped: int
    case_skips: int
    partial_subtest_skips: int
    subtests_passed: int
    subtests_failed: int
    subtests_errored: int
    subtests_skipped: int
    fixture_skips: tuple[tuple[str, str], ...]
    fixture_errors: tuple[str, ...]
    unexpected_successes: int
    modules_loaded: tuple[str, ...]
    module_counts: dict[str, int]
    module_started_counts: dict[str, int]
    module_executed_counts: dict[str, int]
    module_succeeded_counts: dict[str, int]
    module_skipped_counts: dict[str, int]
    module_partial_skipped_counts: dict[str, int]
    passed: bool
    summary: str
    output: str
    problems: tuple[str, ...]


class StructuredSelfTestResult(unittest.TextTestResult):
    """Formal `unittest.TextTestResult` subclass tracking per-method and per-subtest outcomes.

    Does not infer execution counts from `testsRun - len(skipped)` and does not depend
    on private unittest holder class names (such as `_ErrorHolder`, `_FailedTest`, or
    `_SubTest`). Records formal callbacks (`startTest`, `addSuccess`, `addFailure`,
    `addError`, `addExpectedFailure`, `addUnexpectedSuccess`, `addSkip`, `addSubTest`)
    against the discovered `unittest.TestCase` objects.
    """

    def __init__(
        self,
        stream: io.TextIOBase,
        descriptions: bool,
        verbosity: int,
        *,
        discovered_case_modules: dict[int, str],
    ) -> None:
        super().__init__(stream, descriptions, verbosity)
        self._discovered_case_modules = discovered_case_modules
        # Per-test-method deduplicated tracking sets (keyed by id(TestCase))
        self.started_cases: set[int] = set()
        self.succeeded_cases: set[int] = set()
        self.subtest_succeeded_cases: set[int] = set()
        self.failed_cases: set[int] = set()
        self.errored_cases: set[int] = set()
        self.expected_failure_cases: set[int] = set()
        self.unexpected_success_cases: set[int] = set()
        self.skipped_cases: set[int] = set()
        self.subtest_skipped_cases: set[int] = set()
        # Separate subtest-level counters (never conflated with test-method counts)
        self.subtests_passed: int = 0
        self.subtests_failed: int = 0
        self.subtests_errored: int = 0
        self.subtests_skipped: int = 0
        # Module/class fixture-level events (setUpModule / setUpClass / tearDown*)
        self.fixture_skips: list[tuple[str, str]] = []
        self.fixture_errors: list[str] = []

    def startTest(self, test: unittest.TestCase) -> None:
        super().startTest(test)
        if id(test) in self._discovered_case_modules:
            self.started_cases.add(id(test))

    def addSuccess(self, test: unittest.TestCase) -> None:
        super().addSuccess(test)
        if id(test) in self._discovered_case_modules:
            self.succeeded_cases.add(id(test))

    def addFailure(self, test: unittest.TestCase, err: object) -> None:
        super().addFailure(test, err)  # type: ignore[arg-type]
        if id(test) in self._discovered_case_modules:
            self.failed_cases.add(id(test))

    def addError(self, test: unittest.TestCase, err: object) -> None:
        super().addError(test, err)  # type: ignore[arg-type]
        if id(test) in self._discovered_case_modules:
            self.errored_cases.add(id(test))
        elif not isinstance(test, unittest.TestCase):
            # Module/class fixture error (e.g. setUpModule / setUpClass / tearDownModule).
            self.fixture_errors.append(str(test))

    def addExpectedFailure(self, test: unittest.TestCase, err: object) -> None:
        super().addExpectedFailure(test, err)  # type: ignore[arg-type]
        if id(test) in self._discovered_case_modules:
            self.expected_failure_cases.add(id(test))

    def addUnexpectedSuccess(self, test: unittest.TestCase) -> None:
        super().addUnexpectedSuccess(test)
        if id(test) in self._discovered_case_modules:
            self.unexpected_success_cases.add(id(test))

    def addSkip(self, test: unittest.TestCase, reason: str) -> None:
        super().addSkip(test, reason)
        if id(test) in self._discovered_case_modules:
            self.skipped_cases.add(id(test))
            return
        parent_case = getattr(test, "test_case", None)
        if isinstance(test, unittest.TestCase) and parent_case is not None and (
            id(parent_case) in self._discovered_case_modules
        ):
            self.subtest_skipped_cases.add(id(parent_case))
            self.subtests_skipped += 1
            return
        # Module-level or class-level initialization SkipTest (e.g. setUpModule / setUpClass).
        self.fixture_skips.append((str(test), reason))

    def addSubTest(
        self,
        test: unittest.TestCase,
        subtest: unittest.TestCase,
        err: object,
    ) -> None:
        super().addSubTest(test, subtest, err)  # type: ignore[arg-type]
        if id(test) not in self._discovered_case_modules:
            return
        if err is None:
            self.subtests_passed += 1
            self.subtest_succeeded_cases.add(id(test))
            return
        exc_type = err[0] if isinstance(err, tuple) and err else None
        if isinstance(exc_type, type) and issubclass(exc_type, test.failureException):
            self.subtests_failed += 1
            self.failed_cases.add(id(test))
        else:
            self.subtests_errored += 1
            self.errored_cases.add(id(test))


def _top_module_name(case: unittest.TestCase) -> str:
    mod = case.__class__.__module__
    return mod.split(".")[-1] if mod else "<unknown>"


def _collect_discovered_cases(
    suite: unittest.TestSuite,
    loader: unittest.TestLoader,
) -> tuple[list[unittest.TestCase], list[str]]:
    """Collect genuine discovered `unittest.TestCase` objects and formal loader errors."""

    cases: list[unittest.TestCase] = []
    load_errors: list[str] = []

    for err_msg in loader.errors:
        first_line = err_msg.strip().splitlines()[0] if err_msg.strip() else "unittest loader error"
        load_errors.append(f"Test loader error: {first_line}")

    def _walk(node: unittest.TestSuite | unittest.TestCase) -> None:
        if isinstance(node, unittest.TestSuite):
            for child in node:
                _walk(child)
            return
        if not isinstance(node, unittest.TestCase):
            return
        # Loader-synthesized failure wrappers live in `unittest.loader`, not user test modules.
        if node.__class__.__module__ == "unittest.loader":
            if not load_errors:
                load_errors.append(f"Failed to load test module/case: {node.id()}")
            return
        cases.append(node)

    _walk(suite)
    return cases, load_errors


def _empty_fail_report(msg: str) -> SelfTestReport:
    return SelfTestReport(
        discovered_tests=0,
        started_tests=0,
        tests_run=0,
        executed_non_skipped=0,
        succeeded=0,
        failures=0,
        errors=1,
        skipped=0,
        case_skips=0,
        partial_subtest_skips=0,
        subtests_passed=0,
        subtests_failed=0,
        subtests_errored=0,
        subtests_skipped=0,
        fixture_skips=(),
        fixture_errors=(),
        unexpected_successes=0,
        modules_loaded=(),
        module_counts={},
        module_started_counts={},
        module_executed_counts={},
        module_succeeded_counts={},
        module_skipped_counts={},
        module_partial_skipped_counts={},
        passed=False,
        summary=f"FAIL ({msg})",
        output="",
        problems=(msg,),
    )


def run_unittest_suite(
    tests_dir: Path,
    *,
    required_modules: tuple[str, ...] = REQUIRED_TEST_MODULES,
    pattern: str = "test*.py",
    verbosity: int = 2,
    top_level_dir: Path | None = None,
) -> SelfTestReport:
    """Discover and execute unittest cases via formal Python unittest APIs.

    Verifies per-module actual execution outcomes via `StructuredSelfTestResult` so:
    - module-level (`setUpModule`) or class-level (`setUpClass`) skips, empty modules,
      import failures, all-skipped subtests, and all-skipped required modules are rejected;
    - legitimate partial skipping (either across methods or across subTests inside a
      single method when >= 1 subTest genuinely succeeds and 0 fail/error) is accurately
      counted without double-counting the parent method.
    """

    problems: list[str] = []
    if not tests_dir.is_dir():
        return _empty_fail_report(f"Tests directory does not exist: {tests_dir}")

    loader = unittest.TestLoader()
    resolved_dir = tests_dir.resolve()
    tdir = str(top_level_dir.resolve()) if top_level_dir is not None else str(resolved_dir)

    saved_sys_path = list(sys.path)
    removed_modules: dict[str, object] = {}
    if top_level_dir is None:
        candidate_stems = {p.stem for p in resolved_dir.glob("*.py")}
        for mod_name in list(sys.modules):
            mod = sys.modules.get(mod_name)
            mod_file = getattr(mod, "__file__", None)
            if (
                mod_name in required_modules
                or mod_name in candidate_stems
                or (
                    isinstance(mod_file, str)
                    and Path(mod_file).resolve().parent == resolved_dir
                )
            ):
                removed_modules[mod_name] = sys.modules.pop(mod_name)

    try:
        suite = loader.discover(
            start_dir=str(resolved_dir),
            pattern=pattern,
            top_level_dir=tdir,
        )
        cases, load_errors = _collect_discovered_cases(suite, loader)
        problems.extend(load_errors)

        discovered_case_modules: dict[int, str] = {}
        module_counts: dict[str, int] = {}
        for case in cases:
            mname = _top_module_name(case)
            discovered_case_modules[id(case)] = mname
            module_counts[mname] = module_counts.get(mname, 0) + 1

        def _make_result(
            stream: io.TextIOBase,
            descriptions: bool,
            run_verbosity: int,
        ) -> StructuredSelfTestResult:
            return StructuredSelfTestResult(
                stream,
                descriptions,
                run_verbosity,
                discovered_case_modules=discovered_case_modules,
            )

        stream = io.StringIO()
        runner = unittest.TextTestRunner(
            stream=stream,
            verbosity=verbosity,
            resultclass=_make_result,  # type: ignore[arg-type]
        )
        raw_result = runner.run(suite)
        assert isinstance(raw_result, StructuredSelfTestResult)
        result = raw_result
        output = stream.getvalue()
    finally:
        sys.path[:] = saved_sys_path
        if top_level_dir is None:
            for mod_name in list(sys.modules):
                mod = sys.modules.get(mod_name)
                mod_file = getattr(mod, "__file__", None)
                if isinstance(mod_file, str):
                    try:
                        if Path(mod_file).resolve().parent == resolved_dir:
                            sys.modules.pop(mod_name, None)
                    except OSError:
                        pass
            for mod_name, mod_obj in removed_modules.items():
                sys.modules[mod_name] = mod_obj  # type: ignore[assignment]

    # Method-level deduplicated outcome sets (parent test method counted at most once).
    # Parent-level skips (`result.skipped_cases`, including body `self.skipTest()` outside
    # subTest or `tearDown()` `skipTest()`) MUST disqualify the parent method from being
    # promoted to succeeded via earlier passing subTests.
    partial_subtest_succeeded_cases = (
        result.subtest_succeeded_cases
        - result.succeeded_cases
        - result.skipped_cases
        - result.failed_cases
        - result.errored_cases
        - result.unexpected_success_cases
        - result.expected_failure_cases
    )
    effective_succeeded_cases = result.succeeded_cases | partial_subtest_succeeded_cases
    executed_case_ids = (
        effective_succeeded_cases
        | result.failed_cases
        | result.errored_cases
        | result.expected_failure_cases
        | result.unexpected_success_cases
    )
    fully_skipped_case_ids = (result.skipped_cases | result.subtest_skipped_cases) - executed_case_ids
    partially_skipped_case_ids = (
        (result.subtest_skipped_cases - result.skipped_cases) & effective_succeeded_cases
    )

    module_started_counts: dict[str, int] = {m: 0 for m in module_counts}
    module_executed_counts: dict[str, int] = {m: 0 for m in module_counts}
    module_succeeded_counts: dict[str, int] = {m: 0 for m in module_counts}
    module_skipped_counts: dict[str, int] = {m: 0 for m in module_counts}
    module_partial_skipped_counts: dict[str, int] = {m: 0 for m in module_counts}

    for case_id, mname in discovered_case_modules.items():
        if case_id in result.started_cases:
            module_started_counts[mname] += 1
        if case_id in executed_case_ids:
            module_executed_counts[mname] += 1
        if case_id in effective_succeeded_cases:
            module_succeeded_counts[mname] += 1
        if case_id in fully_skipped_case_ids:
            module_skipped_counts[mname] += 1
        if case_id in partially_skipped_case_ids:
            module_partial_skipped_counts[mname] += 1

    discovered_tests = len(discovered_case_modules)
    started_tests = len(result.started_cases)
    tests_run = result.testsRun
    executed_non_skipped = len(executed_case_ids)
    succeeded = len(effective_succeeded_cases)
    failures = len(result.failures)
    errors = len(result.errors)
    skipped = len(result.skipped)
    case_skips = len(fully_skipped_case_ids)
    partial_subtest_skips = len(partially_skipped_case_ids)
    fixture_skips = tuple(result.fixture_skips)
    fixture_errors = tuple(result.fixture_errors)
    unexpected_successes = len(result.unexpectedSuccesses)

    if discovered_tests == 0:
        problems.append("Zero tests were discovered or executed (Ran 0 tests)")
    elif executed_non_skipped == 0:
        problems.append(
            f"All {discovered_tests} discovered test(s) were skipped or prevented from running; "
            "0 tests actually executed"
        )

    for req_mod in required_modules:
        disc_in_mod = module_counts.get(req_mod, 0)
        if disc_in_mod == 0:
            problems.append(
                f"Required test module '{req_mod}' was missing or contributed 0 discovered test cases"
            )
            continue

        exec_in_mod = module_executed_counts.get(req_mod, 0)
        if exec_in_mod == 0:
            started_in_mod = module_started_counts.get(req_mod, 0)
            succ_in_mod = module_succeeded_counts.get(req_mod, 0)
            skip_in_mod = module_skipped_counts.get(req_mod, 0)
            if skip_in_mod >= disc_in_mod:
                cause = f"all {disc_in_mod} test(s) were skipped"
            elif fixture_errors:
                cause = "blocked by module/class fixture error"
            elif fixture_skips:
                cause = "blocked by module/class initialization SkipTest (setUpModule/setUpClass)"
            else:
                cause = "no test reached an executed non-skipped outcome"
            problems.append(
                f"Required test module '{req_mod}' executed 0 non-skipped test(s) "
                f"(discovered={disc_in_mod}, started={started_in_mod}, succeeded={succ_in_mod}; {cause})"
            )

    if failures > 0:
        problems.append(f"{failures} test failure(s)")
    if errors > 0:
        problems.append(f"{errors} test error(s)")
    if unexpected_successes > 0:
        problems.append(f"{unexpected_successes} unexpected success(es)")

    per_mod_str = ", ".join(
        f"{m}={module_executed_counts.get(m, 0)}/{module_counts[m]}"
        for m in sorted(module_counts)
    )
    subtest_info = (
        f"subtests(pass={result.subtests_passed}, skip={result.subtests_skipped}, "
        f"fail={result.subtests_failed}, err={result.subtests_errored})"
    )
    passed = len(problems) == 0
    if passed:
        summary = (
            f"PASS (discovered={discovered_tests}, started={started_tests}, "
            f"executed={executed_non_skipped}, succeeded={succeeded}, "
            f"skipped={skipped}, case_skips={case_skips}, "
            f"partial_subtest_skips={partial_subtest_skips}, "
            f"fixture_skips={len(fixture_skips)}, {subtest_info}, modules=[{per_mod_str}])"
        )
    else:
        summary = (
            f"FAIL (discovered={discovered_tests}, started={started_tests}, "
            f"executed={executed_non_skipped}, succeeded={succeeded}, "
            f"failures={failures}, errors={errors}, skipped={skipped}, "
            f"case_skips={case_skips}, partial_subtest_skips={partial_subtest_skips}, "
            f"fixture_skips={len(fixture_skips)}, {subtest_info}; "
            + "; ".join(problems)
            + ")"
        )

    return SelfTestReport(
        discovered_tests=discovered_tests,
        started_tests=started_tests,
        tests_run=tests_run,
        executed_non_skipped=executed_non_skipped,
        succeeded=succeeded,
        failures=failures,
        errors=errors,
        skipped=skipped,
        case_skips=case_skips,
        partial_subtest_skips=partial_subtest_skips,
        subtests_passed=result.subtests_passed,
        subtests_failed=result.subtests_failed,
        subtests_errored=result.subtests_errored,
        subtests_skipped=result.subtests_skipped,
        fixture_skips=fixture_skips,
        fixture_errors=fixture_errors,
        unexpected_successes=unexpected_successes,
        modules_loaded=tuple(sorted(module_counts)),
        module_counts=module_counts,
        module_started_counts=module_started_counts,
        module_executed_counts=module_executed_counts,
        module_succeeded_counts=module_succeeded_counts,
        module_skipped_counts=module_skipped_counts,
        module_partial_skipped_counts=module_partial_skipped_counts,
        passed=passed,
        summary=summary,
        output=output,
        problems=tuple(problems),
    )
