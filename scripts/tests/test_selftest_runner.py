"""Regression tests for the reliable structured unittest runner (R1-03 & R2-01)."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.verify_lib.selftest import run_unittest_suite

SIMPLE_PASSING_MODULE = (
    "import unittest\n"
    "class T(unittest.TestCase):\n"
    "    def test_one(self): self.assertEqual(1 + 1, 2)\n"
    "    def test_two(self): self.assertTrue(True)\n"
)


class TestReliableSelfTestRunner(unittest.TestCase):
    def test_rejects_missing_directory_and_empty_test_modules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does_not_exist"
            rep_missing = run_unittest_suite(missing, verbosity=0)
            self.assertFalse(rep_missing.passed)
            self.assertEqual(rep_missing.discovered_tests, 0)

            tdir = Path(tmp) / "empty_mods"
            tdir.mkdir()
            (tdir / "test_diagnostics.py").write_text("# emptied\n", encoding="utf-8")
            (tdir / "test_manual_and_repo.py").write_text("# emptied\n", encoding="utf-8")

            report = run_unittest_suite(tdir, verbosity=0)
            self.assertFalse(report.passed)
            self.assertEqual(report.discovered_tests, 0)
            self.assertEqual(report.tests_run, 0)
            self.assertEqual(report.executed_non_skipped, 0)
            self.assertTrue(any("Zero tests" in p for p in report.problems), report.problems)

    def test_rejects_missing_or_empty_required_test_module(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Missing required module
            tdir_missing = Path(tmp) / "missing_req"
            tdir_missing.mkdir()
            (tdir_missing / "test_diagnostics.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")
            report = run_unittest_suite(tdir_missing, verbosity=0)
            self.assertFalse(report.passed)
            self.assertTrue(
                any("test_manual_and_repo" in p for p in report.problems),
                report.problems,
            )

            # Empty required module alongside passing required module
            tdir_empty = Path(tmp) / "empty_req"
            tdir_empty.mkdir()
            (tdir_empty / "test_diagnostics.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")
            (tdir_empty / "test_manual_and_repo.py").write_text("# no tests here\n", encoding="utf-8")
            rep_empty = run_unittest_suite(tdir_empty, verbosity=0)
            self.assertFalse(rep_empty.passed)
            self.assertEqual(rep_empty.executed_non_skipped, 2)
            self.assertTrue(
                any("test_manual_and_repo" in p and "0 discovered" in p for p in rep_empty.problems),
                rep_empty.problems,
            )

    def test_rejects_import_error_in_required_module(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / "test_diagnostics.py").write_text(
                "import nonexistent_module_xyz_123\n",
                encoding="utf-8",
            )
            (tdir / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")
            report = run_unittest_suite(tdir, verbosity=0)
            self.assertFalse(report.passed)
            self.assertGreaterEqual(report.errors, 1)
            self.assertTrue(
                any("test_diagnostics" in p for p in report.problems),
                report.problems,
            )

    def test_rejects_single_required_module_setup_module_skiptest(self) -> None:
        # Reproduces Codex R2-01: setUpModule SkipTest in test_diagnostics alone.
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / "test_diagnostics.py").write_text(
                "import unittest\n"
                "def setUpModule():\n"
                "    raise unittest.SkipTest('controlled module skip')\n"
                "class T(unittest.TestCase):\n"
                "    def test_a(self): self.assertEqual(1, 1)\n"
                "    def test_b(self): self.assertEqual(2, 2)\n",
                encoding="utf-8",
            )
            (tdir / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")
            (tdir / "test_extra.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            report = run_unittest_suite(tdir, verbosity=0)
            self.assertFalse(report.passed, report.summary)
            self.assertEqual(report.discovered_tests, 6)
            self.assertEqual(report.started_tests, 4)
            self.assertEqual(report.executed_non_skipped, 4)
            self.assertEqual(report.succeeded, 4)
            self.assertEqual(len(report.fixture_skips), 1)
            self.assertEqual(report.module_counts["test_diagnostics"], 2)
            self.assertEqual(report.module_executed_counts["test_diagnostics"], 0)
            self.assertEqual(report.module_executed_counts["test_manual_and_repo"], 2)
            self.assertTrue(
                any("test_diagnostics" in p and "0 non-skipped" in p for p in report.problems),
                report.problems,
            )

    def test_rejects_both_required_modules_setup_module_skiptest_even_with_other_passing_module(self) -> None:
        # Reproduces Codex R2-01 main exploit: both required modules skipped via setUpModule,
        # while a third non-required module runs 5 real passing tests.
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            skipped_mod = (
                "import unittest\n"
                "def setUpModule():\n"
                "    raise unittest.SkipTest('controlled module skip')\n"
                "class T(unittest.TestCase):\n"
                "    def test_a(self): self.assertEqual(1, 1)\n"
                "    def test_b(self): self.assertEqual(2, 2)\n"
            )
            (tdir / "test_diagnostics.py").write_text(skipped_mod, encoding="utf-8")
            (tdir / "test_manual_and_repo.py").write_text(skipped_mod, encoding="utf-8")
            (tdir / "test_other_runner.py").write_text(
                "import unittest\n"
                "class T(unittest.TestCase):\n"
                "    def test_1(self): self.assertEqual(1, 1)\n"
                "    def test_2(self): self.assertEqual(2, 2)\n"
                "    def test_3(self): self.assertEqual(3, 3)\n"
                "    def test_4(self): self.assertEqual(4, 4)\n"
                "    def test_5(self): self.assertEqual(5, 5)\n",
                encoding="utf-8",
            )

            report = run_unittest_suite(tdir, verbosity=0)
            self.assertFalse(report.passed, report.summary)
            self.assertEqual(report.discovered_tests, 9)
            self.assertEqual(report.started_tests, 5)
            self.assertEqual(report.executed_non_skipped, 5)
            self.assertEqual(report.succeeded, 5)
            self.assertEqual(report.skipped, 2)
            self.assertEqual(len(report.fixture_skips), 2)
            self.assertEqual(report.module_executed_counts["test_diagnostics"], 0)
            self.assertEqual(report.module_executed_counts["test_manual_and_repo"], 0)
            self.assertEqual(report.module_executed_counts["test_other_runner"], 5)
            self.assertTrue(any("test_diagnostics" in p for p in report.problems), report.problems)
            self.assertTrue(any("test_manual_and_repo" in p for p in report.problems), report.problems)

    def test_rejects_setup_class_skiptest_on_sole_class_in_required_module(self) -> None:
        # Reproduces Codex R2-01 #2: single test class in required module raises SkipTest in setUpClass.
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class SoleClass(unittest.TestCase):\n"
                "    @classmethod\n"
                "    def setUpClass(cls):\n"
                "        raise unittest.SkipTest('class-level skip')\n"
                "    def test_a(self): self.assertEqual(1, 1)\n"
                "    def test_b(self): self.assertEqual(2, 2)\n",
                encoding="utf-8",
            )
            (tdir / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            report = run_unittest_suite(tdir, verbosity=0)
            self.assertFalse(report.passed, report.summary)
            self.assertEqual(report.discovered_tests, 4)
            self.assertEqual(report.started_tests, 2)
            self.assertEqual(report.executed_non_skipped, 2)
            self.assertEqual(len(report.fixture_skips), 1)
            self.assertEqual(report.module_executed_counts["test_diagnostics"], 0)
            self.assertTrue(any("test_diagnostics" in p for p in report.problems), report.problems)

    def test_rejects_decorator_skip_of_all_tests_in_required_module(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class T(unittest.TestCase):\n"
                "    @unittest.skip('skipped 1')\n"
                "    def test_s1(self): pass\n"
                "    @unittest.skip('skipped 2')\n"
                "    def test_s2(self): pass\n",
                encoding="utf-8",
            )
            (tdir / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")
            (tdir / "test_extra.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            report = run_unittest_suite(tdir, verbosity=0)
            self.assertFalse(report.passed, report.summary)
            self.assertEqual(report.discovered_tests, 6)
            self.assertEqual(report.started_tests, 6)
            self.assertEqual(report.executed_non_skipped, 4)
            self.assertEqual(report.case_skips, 2)
            self.assertEqual(report.module_executed_counts["test_diagnostics"], 0)
            self.assertEqual(report.module_skipped_counts["test_diagnostics"], 2)
            self.assertTrue(
                any("test_diagnostics" in p and "were skipped" in p for p in report.problems),
                report.problems,
            )

    def test_allows_legitimate_partial_skip_within_required_module(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class T(unittest.TestCase):\n"
                "    @unittest.skip('unix-only branch')\n"
                "    def test_skipped(self): pass\n"
                "    def test_pass_1(self): self.assertEqual(1, 1)\n"
                "    def test_pass_2(self): self.assertEqual(2, 2)\n",
                encoding="utf-8",
            )
            (tdir / "test_manual_and_repo.py").write_text(
                "import unittest\n"
                "class SkippedClass(unittest.TestCase):\n"
                "    @classmethod\n"
                "    def setUpClass(cls):\n"
                "        raise unittest.SkipTest('optional platform group')\n"
                "    def test_opt(self): pass\n"
                "class ActiveClass(unittest.TestCase):\n"
                "    def test_active_1(self): self.assertTrue(True)\n"
                "    def test_active_2(self): self.assertTrue(True)\n",
                encoding="utf-8",
            )

            report = run_unittest_suite(tdir, verbosity=0)
            self.assertTrue(report.passed, report.summary)
            self.assertEqual(report.discovered_tests, 6)
            self.assertEqual(report.started_tests, 5)
            self.assertEqual(report.executed_non_skipped, 4)
            self.assertEqual(report.succeeded, 4)
            self.assertEqual(report.skipped, 2)
            self.assertEqual(report.case_skips, 1)
            self.assertEqual(len(report.fixture_skips), 1)
            self.assertEqual(report.module_executed_counts["test_diagnostics"], 2)
            self.assertEqual(report.module_executed_counts["test_manual_and_repo"], 2)

    def test_rejects_setup_module_and_setup_class_runtime_exceptions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # setUpModule raises RuntimeError
            tdir_mod = Path(tmp) / "mod_err"
            tdir_mod.mkdir()
            (tdir_mod / "test_diagnostics.py").write_text(
                "import unittest\n"
                "def setUpModule():\n"
                "    raise RuntimeError('module setup exploded')\n"
                "class T(unittest.TestCase):\n"
                "    def test_a(self): self.assertEqual(1, 1)\n",
                encoding="utf-8",
            )
            (tdir_mod / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")
            rep_mod = run_unittest_suite(tdir_mod, verbosity=0)
            self.assertFalse(rep_mod.passed)
            self.assertEqual(rep_mod.errors, 1)
            self.assertEqual(len(rep_mod.fixture_errors), 1)
            self.assertEqual(rep_mod.module_executed_counts["test_diagnostics"], 0)

            # setUpClass raises RuntimeError
            tdir_cls = Path(tmp) / "cls_err"
            tdir_cls.mkdir()
            (tdir_cls / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class T(unittest.TestCase):\n"
                "    @classmethod\n"
                "    def setUpClass(cls):\n"
                "        raise RuntimeError('class setup exploded')\n"
                "    def test_a(self): self.assertEqual(1, 1)\n",
                encoding="utf-8",
            )
            (tdir_cls / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")
            rep_cls = run_unittest_suite(tdir_cls, verbosity=0)
            self.assertFalse(rep_cls.passed)
            self.assertEqual(rep_cls.errors, 1)
            self.assertEqual(len(rep_cls.fixture_errors), 1)
            self.assertEqual(rep_cls.module_executed_counts["test_diagnostics"], 0)

    def test_rejects_test_failure_and_unexpected_success(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class T(unittest.TestCase):\n"
                "    def test_fail(self): self.assertEqual(1, 2)\n"
                "    @unittest.expectedFailure\n"
                "    def test_unexp(self): self.assertEqual(1, 1)\n",
                encoding="utf-8",
            )
            (tdir / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            report = run_unittest_suite(tdir, verbosity=0)
            self.assertFalse(report.passed)
            self.assertEqual(report.failures, 1)
            self.assertEqual(report.unexpected_successes, 1)
            self.assertEqual(report.executed_non_skipped, 4)
            self.assertEqual(report.succeeded, 2)
            self.assertEqual(report.module_succeeded_counts["test_diagnostics"], 0)

    def test_accepts_multiple_passing_modules_and_reports_exact_counts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / "test_diagnostics.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")
            (tdir / "test_manual_and_repo.py").write_text(
                "import unittest\n"
                "class T(unittest.TestCase):\n"
                "    def test_subtests(self):\n"
                "        for x in (1, 2, 3):\n"
                "            with self.subTest(x=x):\n"
                "                self.assertGreater(x, 0)\n",
                encoding="utf-8",
            )
            (tdir / "test_extra_feature.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            report = run_unittest_suite(tdir, verbosity=0)
            self.assertTrue(report.passed, report.summary)
            self.assertEqual(report.discovered_tests, 5)
            self.assertEqual(report.started_tests, 5)
            self.assertEqual(report.tests_run, 5)
            self.assertEqual(report.executed_non_skipped, 5)
            self.assertEqual(report.succeeded, 5)
            self.assertEqual(report.failures, 0)
            self.assertEqual(report.errors, 0)
            self.assertEqual(report.skipped, 0)
            self.assertEqual(report.fixture_skips, ())
            self.assertEqual(
                report.modules_loaded,
                ("test_diagnostics", "test_extra_feature", "test_manual_and_repo"),
            )
            self.assertEqual(
                report.module_counts,
                {"test_diagnostics": 2, "test_manual_and_repo": 1, "test_extra_feature": 2},
            )
            self.assertEqual(
                report.module_executed_counts,
                {"test_diagnostics": 2, "test_manual_and_repo": 1, "test_extra_feature": 2},
            )
            self.assertEqual(
                report.module_succeeded_counts,
                {"test_diagnostics": 2, "test_manual_and_repo": 1, "test_extra_feature": 2},
            )
            self.assertEqual(report.subtests_passed, 3)
            self.assertEqual(report.subtests_skipped, 0)
            self.assertEqual(report.partial_subtest_skips, 0)

    def test_subtest_partial_skip_and_edge_cases(self) -> None:
        # 1. Sole method in required module: 1 subTest passes, 1 subTest skips (Codex R3-03 repro)
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp) / "pass_then_skip"
            tdir.mkdir()
            (tdir / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_partial(self):\n"
                "        with self.subTest(i=1):\n"
                "            self.assertEqual(2 * 3, 6)\n"
                "        with self.subTest(i=2):\n"
                "            self.skipTest('controlled skip')\n",
                encoding="utf-8",
            )
            (tdir / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            rep = run_unittest_suite(tdir, verbosity=0)
            self.assertTrue(rep.passed, rep.summary)
            self.assertEqual(rep.discovered_tests, 3)
            self.assertEqual(rep.executed_non_skipped, 3)
            self.assertEqual(rep.succeeded, 3)
            self.assertEqual(rep.skipped, 1)
            self.assertEqual(rep.case_skips, 0)
            self.assertEqual(rep.partial_subtest_skips, 1)
            self.assertEqual(rep.subtests_passed, 1)
            self.assertEqual(rep.subtests_skipped, 1)
            self.assertEqual(rep.module_executed_counts["test_diagnostics"], 1)
            self.assertEqual(rep.module_succeeded_counts["test_diagnostics"], 1)
            self.assertEqual(rep.module_skipped_counts["test_diagnostics"], 0)
            self.assertEqual(rep.module_partial_skipped_counts["test_diagnostics"], 1)

            # 2. Skip first, pass second (order independence)
            tdir2 = Path(tmp) / "skip_then_pass"
            tdir2.mkdir()
            (tdir2 / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_partial(self):\n"
                "        with self.subTest(i=1):\n"
                "            self.skipTest('first skip')\n"
                "        with self.subTest(i=2):\n"
                "            self.assertEqual(2 * 3, 6)\n",
                encoding="utf-8",
            )
            (tdir2 / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            rep2 = run_unittest_suite(tdir2, verbosity=0)
            self.assertTrue(rep2.passed, rep2.summary)
            self.assertEqual(rep2.module_executed_counts["test_diagnostics"], 1)
            self.assertEqual(rep2.subtests_passed, 1)
            self.assertEqual(rep2.subtests_skipped, 1)

            # 3. Multiple subTests pass + multiple skip: parent method counted ONCE, not 3x
            tdir3 = Path(tmp) / "multi_subtest"
            tdir3.mkdir()
            (tdir3 / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_multi(self):\n"
                "        for i in range(5):\n"
                "            with self.subTest(i=i):\n"
                "                if i in (1, 3):\n"
                "                    self.skipTest('odd skip')\n"
                "                self.assertGreaterEqual(i, 0)\n",
                encoding="utf-8",
            )
            (tdir3 / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            rep3 = run_unittest_suite(tdir3, verbosity=0)
            self.assertTrue(rep3.passed, rep3.summary)
            self.assertEqual(rep3.discovered_tests, 3)
            self.assertEqual(rep3.executed_non_skipped, 3)
            self.assertEqual(rep3.succeeded, 3)
            self.assertEqual(rep3.subtests_passed, 3)
            self.assertEqual(rep3.subtests_skipped, 2)
            self.assertEqual(rep3.module_executed_counts["test_diagnostics"], 1)

            # 4. ALL subTests skipped in sole method of required module -> MUST REJECT
            tdir4 = Path(tmp) / "all_subtests_skipped"
            tdir4.mkdir()
            (tdir4 / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_all_skipped(self):\n"
                "        with self.subTest(i=1):\n"
                "            self.skipTest('s1')\n"
                "        with self.subTest(i=2):\n"
                "            self.skipTest('s2')\n",
                encoding="utf-8",
            )
            (tdir4 / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            rep4 = run_unittest_suite(tdir4, verbosity=0)
            self.assertFalse(rep4.passed, rep4.summary)
            self.assertEqual(rep4.module_executed_counts["test_diagnostics"], 0)
            self.assertEqual(rep4.module_skipped_counts["test_diagnostics"], 1)
            self.assertEqual(rep4.subtests_passed, 0)
            self.assertEqual(rep4.subtests_skipped, 2)
            self.assertTrue(any("test_diagnostics" in p for p in rep4.problems), rep4.problems)

            # 5. Passing subTest followed by failing subTest -> MUST FAIL
            tdir5 = Path(tmp) / "pass_then_fail"
            tdir5.mkdir()
            (tdir5 / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_fail(self):\n"
                "        with self.subTest(i=1):\n"
                "            self.assertEqual(1, 1)\n"
                "        with self.subTest(i=2):\n"
                "            self.assertEqual(1, 2)\n",
                encoding="utf-8",
            )
            (tdir5 / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            rep5 = run_unittest_suite(tdir5, verbosity=0)
            self.assertFalse(rep5.passed)
            self.assertEqual(rep5.failures, 1)
            self.assertEqual(rep5.subtests_passed, 1)
            self.assertEqual(rep5.subtests_failed, 1)
            self.assertEqual(rep5.module_succeeded_counts["test_diagnostics"], 0)

            # 6. Passing subTest followed by erroring subTest -> MUST FAIL
            tdir6 = Path(tmp) / "pass_then_error"
            tdir6.mkdir()
            (tdir6 / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_err(self):\n"
                "        with self.subTest(i=1):\n"
                "            self.assertEqual(1, 1)\n"
                "        with self.subTest(i=2):\n"
                "            raise RuntimeError('boom')\n",
                encoding="utf-8",
            )
            (tdir6 / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            rep6 = run_unittest_suite(tdir6, verbosity=0)
            self.assertFalse(rep6.passed)
            self.assertEqual(rep6.errors, 1)
            self.assertEqual(rep6.subtests_passed, 1)
            self.assertEqual(rep6.subtests_errored, 1)
            self.assertEqual(rep6.module_succeeded_counts["test_diagnostics"], 0)

            # 7. Mixed module: normal pass + full @unittest.skip + partial subTest skip
            tdir7 = Path(tmp) / "mixed_methods"
            tdir7.mkdir()
            (tdir7 / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_normal(self):\n"
                "        self.assertEqual(1, 1)\n"
                "    @unittest.skip('full skip')\n"
                "    def test_full_skip(self):\n"
                "        pass\n"
                "    def test_partial(self):\n"
                "        with self.subTest(i=1):\n"
                "            self.assertTrue(True)\n"
                "        with self.subTest(i=2):\n"
                "            self.skipTest('sub skip')\n",
                encoding="utf-8",
            )
            (tdir7 / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            rep7 = run_unittest_suite(tdir7, verbosity=0)
            self.assertTrue(rep7.passed, rep7.summary)
            self.assertEqual(rep7.discovered_tests, 5)
            self.assertEqual(rep7.executed_non_skipped, 4)
            self.assertEqual(rep7.succeeded, 4)
            self.assertEqual(rep7.case_skips, 1)
            self.assertEqual(rep7.partial_subtest_skips, 1)
            self.assertEqual(rep7.skipped, 2)
            self.assertEqual(rep7.module_executed_counts["test_diagnostics"], 2)
            self.assertEqual(rep7.module_skipped_counts["test_diagnostics"], 1)
            self.assertEqual(rep7.module_partial_skipped_counts["test_diagnostics"], 1)

    def test_parent_skip_after_passing_subtests_never_counts_as_succeeded(self) -> None:
        # Regression tests for R4-01: parent-level SkipTest (in method body or tearDown)
        # must disqualify the parent method from being counted as succeeded/executed,
        # while preserving accurate subTest statistics and failure/error precedence.
        with tempfile.TemporaryDirectory() as tmp:
            # 1. Passing subTest followed by ordinary parent self.skipTest() outside subTest
            d1 = Path(tmp) / "body_parent_skip"
            d1.mkdir()
            (d1 / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_partial(self):\n"
                "        with self.subTest(i=1):\n"
                "            self.assertEqual(2 * 3, 6)\n"
                "        self.skipTest('ordinary parent skip')\n",
                encoding="utf-8",
            )
            (d1 / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            r1 = run_unittest_suite(d1, verbosity=0)
            self.assertFalse(r1.passed, r1.summary)
            self.assertEqual(r1.discovered_tests, 3)
            self.assertEqual(r1.executed_non_skipped, 2)
            self.assertEqual(r1.succeeded, 2)
            self.assertEqual(r1.case_skips, 1)
            self.assertEqual(r1.partial_subtest_skips, 0)
            self.assertEqual(r1.subtests_passed, 1)
            self.assertEqual(r1.subtests_skipped, 0)
            self.assertEqual(r1.failures, 0)
            self.assertEqual(r1.errors, 0)
            self.assertEqual(r1.module_executed_counts["test_diagnostics"], 0)
            self.assertEqual(r1.module_succeeded_counts["test_diagnostics"], 0)
            self.assertEqual(r1.module_skipped_counts["test_diagnostics"], 1)
            self.assertEqual(r1.module_partial_skipped_counts["test_diagnostics"], 0)
            self.assertTrue(any("test_diagnostics" in p for p in r1.problems), r1.problems)

            # 2. Passing subTest followed by tearDown() self.skipTest()
            d2 = Path(tmp) / "teardown_parent_skip"
            d2.mkdir()
            (d2 / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_partial(self):\n"
                "        with self.subTest(i=1):\n"
                "            self.assertEqual(2 * 3, 6)\n"
                "    def tearDown(self):\n"
                "        self.skipTest('teardown skip')\n",
                encoding="utf-8",
            )
            (d2 / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            r2 = run_unittest_suite(d2, verbosity=0)
            self.assertFalse(r2.passed, r2.summary)
            self.assertEqual(r2.executed_non_skipped, 2)
            self.assertEqual(r2.succeeded, 2)
            self.assertEqual(r2.case_skips, 1)
            self.assertEqual(r2.partial_subtest_skips, 0)
            self.assertEqual(r2.subtests_passed, 1)
            self.assertEqual(r2.subtests_skipped, 0)
            self.assertEqual(r2.failures, 0)
            self.assertEqual(r2.errors, 0)
            self.assertEqual(r2.module_executed_counts["test_diagnostics"], 0)
            self.assertEqual(r2.module_succeeded_counts["test_diagnostics"], 0)
            self.assertEqual(r2.module_skipped_counts["test_diagnostics"], 1)
            self.assertEqual(r2.module_partial_skipped_counts["test_diagnostics"], 0)
            self.assertTrue(any("test_diagnostics" in p for p in r2.problems), r2.problems)

            # 3. Passing subTest + skipped subTest, followed by parent skipTest()
            d3 = Path(tmp) / "subtest_pass_skip_then_parent_skip"
            d3.mkdir()
            (d3 / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_both_then_parent_skip(self):\n"
                "        with self.subTest(i=1):\n"
                "            self.assertEqual(2 * 3, 6)\n"
                "        with self.subTest(i=2):\n"
                "            self.skipTest('sub skip')\n"
                "        self.skipTest('parent skip overrides')\n",
                encoding="utf-8",
            )
            (d3 / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            r3 = run_unittest_suite(d3, verbosity=0)
            self.assertFalse(r3.passed, r3.summary)
            self.assertEqual(r3.executed_non_skipped, 2)
            self.assertEqual(r3.succeeded, 2)
            self.assertEqual(r3.case_skips, 1)
            self.assertEqual(r3.partial_subtest_skips, 0)
            self.assertEqual(r3.subtests_passed, 1)
            self.assertEqual(r3.subtests_skipped, 1)
            self.assertEqual(r3.module_executed_counts["test_diagnostics"], 0)
            self.assertEqual(r3.module_succeeded_counts["test_diagnostics"], 0)
            self.assertEqual(r3.module_skipped_counts["test_diagnostics"], 1)
            self.assertEqual(r3.module_partial_skipped_counts["test_diagnostics"], 0)

            # 4. Failing subTest followed by parent skipTest() MUST still fail (never masked by skip)
            d4 = Path(tmp) / "subtest_fail_then_parent_skip"
            d4.mkdir()
            (d4 / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_fail_then_skip(self):\n"
                "        with self.subTest(i=1):\n"
                "            self.assertEqual(1, 2)\n"
                "        self.skipTest('skip after fail')\n",
                encoding="utf-8",
            )
            (d4 / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            r4 = run_unittest_suite(d4, verbosity=0)
            self.assertFalse(r4.passed, r4.summary)
            self.assertEqual(r4.failures, 1)
            self.assertEqual(r4.errors, 0)
            self.assertEqual(r4.module_succeeded_counts["test_diagnostics"], 0)
            self.assertEqual(r4.module_executed_counts["test_diagnostics"], 1)
            self.assertEqual(r4.module_skipped_counts["test_diagnostics"], 0)
            self.assertEqual(r4.module_partial_skipped_counts["test_diagnostics"], 0)

            # 5. Erroring subTest followed by parent skipTest() MUST still error
            d5 = Path(tmp) / "subtest_err_then_parent_skip"
            d5.mkdir()
            (d5 / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_err_then_skip(self):\n"
                "        with self.subTest(i=1):\n"
                "            raise RuntimeError('subtest boom')\n"
                "        self.skipTest('skip after error')\n",
                encoding="utf-8",
            )
            (d5 / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            r5 = run_unittest_suite(d5, verbosity=0)
            self.assertFalse(r5.passed, r5.summary)
            self.assertEqual(r5.failures, 0)
            self.assertEqual(r5.errors, 1)
            self.assertEqual(r5.module_succeeded_counts["test_diagnostics"], 0)
            self.assertEqual(r5.module_executed_counts["test_diagnostics"], 1)
            self.assertEqual(r5.module_skipped_counts["test_diagnostics"], 0)
            self.assertEqual(r5.module_partial_skipped_counts["test_diagnostics"], 0)

            # 6. Mixed module: 1 real passing method + 1 parent-skipped-after-subtest method -> PASS with exact split
            d6 = Path(tmp) / "mixed_normal_and_parent_skip"
            d6.mkdir()
            (d6 / "test_diagnostics.py").write_text(
                "import unittest\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_real_pass(self):\n"
                "        self.assertEqual(1 + 1, 2)\n"
                "    def test_parent_skip_after_sub(self):\n"
                "        with self.subTest(i=1):\n"
                "            self.assertEqual(2 * 3, 6)\n"
                "        self.skipTest('parent skip')\n",
                encoding="utf-8",
            )
            (d6 / "test_manual_and_repo.py").write_text(SIMPLE_PASSING_MODULE, encoding="utf-8")

            r6 = run_unittest_suite(d6, verbosity=0)
            self.assertTrue(r6.passed, r6.summary)
            self.assertEqual(r6.discovered_tests, 4)
            self.assertEqual(r6.executed_non_skipped, 3)
            self.assertEqual(r6.succeeded, 3)
            self.assertEqual(r6.case_skips, 1)
            self.assertEqual(r6.partial_subtest_skips, 0)
            self.assertEqual(r6.subtests_passed, 1)
            self.assertEqual(r6.subtests_skipped, 0)
            self.assertEqual(r6.module_executed_counts["test_diagnostics"], 1)
            self.assertEqual(r6.module_succeeded_counts["test_diagnostics"], 1)
            self.assertEqual(r6.module_skipped_counts["test_diagnostics"], 1)
            self.assertEqual(r6.module_partial_skipped_counts["test_diagnostics"], 0)


if __name__ == "__main__":
    unittest.main()
