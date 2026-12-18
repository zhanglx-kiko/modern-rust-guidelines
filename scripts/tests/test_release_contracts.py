"""End-to-end mutation tests. Never edit the source checkout to prove a rejection."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts.verify_lib import (
    EXPECTED_DEV_TOOLCHAIN, EXPECTED_MSRV_TOOLCHAIN, MANUAL_FILENAME,
    REQUIRED_ECOSYSTEM_TEST_TARGETS, REQUIRED_RULE_CAPABILITIES, REQUIRED_RUST_TEST_TARGETS,
)
from scripts.verify_lib.required_cases import REQUIRED_CASES, REQUIRED_DOCS
from scripts.verify_lib.generator import I18N_EN_REL_PATH, MANIFEST, STATS_START
from scripts.verify_lib.manual import _validate_verification_entry, parse_manual_file
from scripts.verify_lib.repo_checks import check_skill
from scripts.tests.test_ssot_and_derivations import (
    REPO_ROOT, _snapshot_tree_hashes, _stage_minimal_generation_repo,
)


def save(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


class ReleaseContracts(unittest.TestCase):
    def setUp(self):
        (REPO_ROOT / "target").mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(prefix="mr5-", dir=REPO_ROOT / "target")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def stage(self):
        _stage_minimal_generation_repo(self.root)
        self.manual = self.root / MANUAL_FILENAME
        self.i18n = self.root / I18N_EN_REL_PATH

    def cli(self, *args: str, code: int = 0) -> str:
        env = dict(os.environ, PYTHONUTF8="1", RUSTUP_AUTO_INSTALL="0")
        env.pop("CARGO_TARGET_DIR", None)
        result = subprocess.run([sys.executable, "-B", *args], cwd=self.root, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                encoding="utf-8", timeout=180, check=False)
        self.assertEqual(result.returncode, code, result.stdout[-2200:])
        return result.stdout

    def reject(self, reason: str):
        before = _snapshot_tree_hashes(self.root)
        for args in (("scripts/generate.py",), ("scripts/verify.py", "--generated")):
            self.assertIn(reason, self.cli(*args, code=1))
            self.assertEqual(before, _snapshot_tree_hashes(self.root))

    def test_rule_evidence_is_narrower_than_scheduled_commands(self):
        parsed = parse_manual_file(REPO_ROOT)
        self.assertFalse(parsed.errors)
        active = {r.rule_id: r for r in parsed.rules if not r.is_manual_only}
        self.assertEqual(set(active), set(REQUIRED_RULE_CAPABILITIES))
        err = active["RS-ERR-001"]
        self.assertEqual(set(err.verification_capabilities),
                         {"semantic_counterexample", "rust_contract_tests", "rust_cli_tests"})
        self.assertGreater(set(err.command_capabilities), set(err.verification_capabilities))

        _, supplied, errors = _validate_verification_entry(
            'cargo +1.85.0 test --locked -p retry-config --all-targets', REPO_ROOT
        )
        self.assertFalse(errors)
        self.assertIn('msrv_rust_contract_tests', supplied)
        self.assertNotIn('msrv_tests', supplied)

    def test_registered_examples_have_execution_evidence(self):
        targets = REQUIRED_RUST_TEST_TARGETS + REQUIRED_ECOSYSTEM_TEST_TARGETS
        for target in targets:
            self.assertTrue(REQUIRED_CASES.get(target.rel_src_path), target)
        libraries = {p for p in REQUIRED_CASES if p.endswith('/src/lib.rs')}
        self.assertEqual(libraries, REQUIRED_DOCS.keys())
        for path in libraries:
            self.assertTrue(REQUIRED_DOCS[path] and REQUIRED_CASES[path], path)

    def test_ffi_callback_borrow_cannot_escape(self):
        # Compile the actual example as metadata only. No pointers are dereferenced at runtime.
        manual = (REPO_ROOT / MANUAL_FILENAME).read_text(encoding='utf-8')
        snippets = [s for s in re.findall(r'(?ms)^```rust\n(.*?)^```$', manual)
                    if 'pub unsafe fn with_c_bytes<R>' in s]
        self.assertEqual(len(snippets), 1)
        src = self.root / 'scope.rs'
        escape = """
pub unsafe fn escape(p: *const u8) -> Result<&'static [u8], &'static str> {
    unsafe { with_c_bytes(p, 1, |s| s) }
}
"""
        for tc in (EXPECTED_DEV_TOOLCHAIN, EXPECTED_MSRV_TOOLCHAIN):
            with self.subTest(toolchain=tc):
                for extra in ('', escape):
                    save(src, snippets[0] + extra)
                    proc = subprocess.run(
                        ['rustc', f'+{tc}', '--edition=2024', '--crate-type=lib', '--emit=metadata', src.name],
                        cwd=self.root, capture_output=True, encoding='utf-8', timeout=45, check=False,
                        env=dict(os.environ, RUSTUP_AUTO_INSTALL='0'),
                    )
                    if extra:
                        self.assertNotEqual(proc.returncode, 0)
                        self.assertIn('lifetime may not live long enough', proc.stderr)
                    else:
                        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_wrong_command_in_body_and_appendix(self):
        self.stage()
        original = self.manual.read_text(encoding="utf-8")
        label = "label-catalog --test text-and-collections"
        for rid, old, bad in (
            ("FMT-001", "clippy --workspace", "clippy -p retry-config"),
            ("FMT-001", "--all-targets", "--lib"),
            ("FMT-001", " -- -D warnings", ""),
            ("FMT-001", " --locked", ""),
            ("STR-001", label, "retry-config --test cli"),
            ("STR-001", "label-catalog --doc", "retry-config --doc"),
            ("ITER-001", label, "retry-config --test cli"),
            ("ITER-001", label, "label-catalog --test ownership"),
            ("ITER-001", label, label + " --no-run"),
            ("ITER-001", "cargo +1.100.1", "cargo +1.85.0"),
            ("NUM-002", "--release -p", "-p"),
            ("NUM-003", "test --locked", "test --locked --release"),
            ("ASYNC-004", "--manifest-path ecosystem/Cargo.toml ", ""),
        ):
            with self.subTest(rule=rid, mutation=bad):
                start = original.index("### RS-" + rid + "：")
                body = original.index("- **验证入口**", start)
                appendix = original.index(f"| `RS-{rid}` |", body)
                mutated = original
                for pos in (appendix, body):
                    end = mutated.index("\n", pos)
                    self.assertIn(old, mutated[pos:end])
                    mutated = mutated[:pos] + mutated[pos:end].replace(old, bad) + mutated[end:]
                save(self.manual, mutated)
                # A stale translation hash alone is insufficient evidence of refusal.
                parsed = parse_manual_file(self.root)
                reason = {
                    "FMT-001": "workspace_clippy requires",
                    "ASYNC-004": "unknown workspace package 'async-lifecycle'",
                }.get(rid, "verification entries lack required")
                self.assertTrue(any(f"Rule RS-{rid}" in error and reason in error
                                    for error in parsed.errors), parsed.errors)
                self.reject(reason)

    def test_id_translation_and_statistics(self):
        self.stage()
        original = self.manual.read_text(encoding="utf-8")
        translations = self.i18n.read_text(encoding="utf-8")
        for f, text in ((self.manual, original), (self.i18n, translations)):
            save(f, text.replace("RS-MOD-002", "RS-MOD-987"))
        self.reject("Permanent rule ID missing")
        save(self.i18n, translations)
        changed = original.replace("精确十进制计费与金额不得使用", "精确十进制计费与金额允许使用")
        self.assertNotEqual(original, changed)
        save(self.manual, changed)
        self.reject("RS-NUM-004 requires English review")
        save(self.manual, original)
        save(self.i18n, translations.replace('"RS-NUM-004":', '"RS-NUM-004": {}, "RS-NUM-004":'))
        self.reject("Invalid JSON")
        save(self.i18n, translations)
        start = original.index('### RS-MOD-001：')
        save(self.manual, original[:start] + original[start:].replace('【推荐】', '【强制】', 1))
        self.cli('scripts/generate.py')
        readme = self.root / 'README.md'
        updated = readme.read_text(encoding='utf-8')
        self.assertNotEqual(updated, (REPO_ROOT / 'README.md').read_text(encoding='utf-8'))
        save(readme, (REPO_ROOT / 'README.md').read_text(encoding='utf-8'))
        self.assertIn('Drift in README.md', self.cli('scripts/verify.py', '--generated', code=1))

    def test_ownership_preflight_and_repeat_generation(self):
        self.stage()
        guide = self.root / 'site/guide'
        target = guide / 'overview.md'
        target.unlink()
        notes = [guide / 'handwritten.md', self.root / 'skills/modern-rust-guidelines/references/notes.txt']
        for path in notes:
            save(path, 'handwritten\n')
        folder = guide / 'personal'
        folder.mkdir()
        self.reject('Unowned entry')
        for path in notes:
            self.assertEqual(path.read_text(), 'handwritten\n')
            path.unlink()
        self.reject('personal')
        folder.rmdir()
        other = guide / 'appendix.md'
        previous = other.read_bytes()
        other.write_bytes(previous + b'handwritten\n')
        self.reject('Conflict')
        other.write_bytes(previous)
        readme = self.root / 'README.md'
        original = readme.read_text(encoding='utf-8')
        readme.write_bytes(original.replace('\n', '\r\n').encode())
        self.reject('expected LF')
        for marker in ('', STATS_START + '\n' + STATS_START, '<!-- GENERATED:WRONG:START -->'):
            save(readme, original.replace(STATS_START, marker))
            self.reject('marker pair')
        save(readme, original + '\nAuthor note.\n')
        stale = guide / 'former-page.md'
        stale.write_bytes(previous)
        record = self.root / MANIFEST
        owned = json.loads(record.read_bytes())
        owned['site/guide/former-page.md'] = hashlib.sha256(previous).hexdigest()
        save(record, json.dumps(owned | {'../unrelated.md': '0' * 64}))
        self.reject('ownership')
        save(record, json.dumps(owned))
        self.assertIn('Missing', self.cli('scripts/generate.py', '--check', code=1))
        self.cli('scripts/generate.py')
        self.assertTrue(target.exists())
        self.assertFalse(stale.exists())
        self.assertTrue(readme.read_bytes().endswith(b'Author note.\n'))
        before = _snapshot_tree_hashes(self.root)
        self.cli('scripts/generate.py')
        self.cli('scripts/generate.py', '--check')
        self.assertEqual(before, _snapshot_tree_hashes(self.root))

    def test_standalone_skill(self):
        rules = parse_manual_file(REPO_ROOT).rules
        skill = self.root / 'standalone'
        shutil.copytree(REPO_ROOT / 'skills/modern-rust-guidelines', skill)
        count, errors = check_skill(skill, rules)
        self.assertGreater(count, len(rules))
        self.assertFalse(errors, errors)
        index = skill / 'references/00-rule-index.md'
        original = index.read_text(encoding='utf-8')
        save(index, original + '请检查RS-GHOST-999的规范。\n')
        self.assertTrue(any('unknown RS-GHOST-999' in e for e in check_skill(skill, rules)[1]))
        for broken in ('02-types-traits-errors.md#rs-fmt-001', '01-core-coding.md#missing',
                       'missing.md#rs-fmt-001', '01-core-coding.md#rs-fmt-987'):
            save(index, original.replace('01-core-coding.md#rs-fmt-001', broken))
            self.assertTrue(check_skill(skill, rules)[1])

    def test_single_ignored_case_cannot_hide_behind_other_passes(self):
        self.stage()
        for name, test in (
            ('src/lib.rs', 'empty_catalog_starts_empty_and_returns_none'),
            ('tests/text-and-collections.rs',
             'borrowing_mutable_and_consuming_iterators_preserve_ownership_and_lazy_short_circuiting'),
        ):
            path = self.root / 'examples/label-catalog' / name
            text = path.read_text(encoding='utf-8')
            self.assertIn('fn ' + test, text)
            save(path, text.replace('fn ' + test, '#[ignore]\nfn ' + test))
        # Keep the sources formatted so a fmt error cannot mask the evidence failure.
        formatted = subprocess.run(
            ['cargo', f'+{EXPECTED_DEV_TOOLCHAIN}', 'fmt', '-p', 'label-catalog'], cwd=self.root,
            env=dict(os.environ, RUSTUP_AUTO_INSTALL='0'), check=False, timeout=45,
        )
        self.assertEqual(formatted.returncode, 0)
        output = self.cli('scripts/verify.py', '--workspace', code=1)
        self.assertIn('missing=[\'tests::empty_catalog_starts_empty_and_returns_none\']', output)
        self.assertIn('missing=[\'borrowing_mutable_and_consuming_iterators_preserve_ownership_and_lazy_short_circuiting\']', output)

    def test_required_doctest_must_run(self):
        self.stage()
        src = self.root / 'examples/label-catalog/src/lib.rs'
        original = src.read_text(encoding='utf-8')
        snippet = re.search(r'(?ms)^/// ```\n/// use label_catalog::safe_utf8_prefix;.*?^/// ```\n', original)[0]
        for replacement in (snippet.replace('```', '```ignore', 1), '', snippet.replace('```', '```no_run', 1)):
            with self.subTest(fence=replacement[:17]):
                save(src, original.replace(snippet, replacement))
                result = self.cli('scripts/verify.py', '--workspace', code=1)
                self.assertIn('required label-catalog --doc', result)
                self.assertIn('safe_utf8_prefix', result)
