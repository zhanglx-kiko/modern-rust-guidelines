"""Regression tests for P3-R1-04 (all 7 Codex broken inputs), P3-R1-06 (stable rustdoc compile_fail),
P4-A (unified SSOT derivation, drift detection, read-only --check, double-run idempotence), and P4-C configs."""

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

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.verify_lib import (
    EXPECTED_DEV_TOOLCHAIN,
    EXPECTED_MSRV_TOOLCHAIN,
    MANUAL_FILENAME,
    REQUIRED_WORKSPACE_MEMBERS,
)
from scripts.verify_lib.configs_check import check_configs_static
from scripts.verify_lib.generator import (
    I18N_EN_REL_PATH,
    SITE_GUIDE_DIR,
    SKILL_REFS_DIR,
    check_generated_artifacts,
    write_generated_artifacts,
)
from scripts.verify_lib.manual import (
    _validate_verification_entry,
    parse_manual_text,
)


def _snapshot_tree_hashes(root: Path) -> dict[str, str]:
    digests: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            rel = p.relative_to(root).as_posix()
            digests[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return digests


def _stage_minimal_generation_repo(dst: Path) -> None:
    """Create an isolated temporary copy of all SSOT inputs & generated outputs (zero mutation of REPO_ROOT)."""

    for rel_file in (
        MANUAL_FILENAME,
        "Cargo.toml",
        "Cargo.lock",
        "rust-toolchain.toml",
        "rustfmt.toml",
        "LICENSE",
        "ai/AGENTS.md",
        "README.md", "README_EN.md", "site/index.md", "site/en/index.md",
        I18N_EN_REL_PATH,
        "site/en/rule-reference.md",
        "site/.vitepress/generated-sidebar.mjs",
    ):
        src = REPO_ROOT / rel_file
        target = dst / rel_file
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)

    for rel_dir in (
        *REQUIRED_WORKSPACE_MEMBERS,
        "ecosystem",
        "fixtures",
        "scripts",
        "configs",
        "skills",
        SITE_GUIDE_DIR,
    ):
        src_dir = REPO_ROOT / rel_dir
        target_dir = dst / rel_dir
        shutil.copytree(
            src_dir,
            target_dir,
            ignore=shutil.ignore_patterns("__pycache__", "target", "node_modules"),
        )


class TestP3R1HardeningAndDerivations(unittest.TestCase):
    def setUp(self) -> None:
        self.real_manual = (REPO_ROOT / MANUAL_FILENAME).read_text(encoding="utf-8")

    def test_p3_r1_04_all_seven_codex_broken_inputs_are_rejected(self) -> None:
        # (1) Placeholder TODO inside pure manual rule's `人工检查要求`.
        broken_todo = self.real_manual.replace(
            "检查对象：crate 的模块目录结构",
            "检查对象：TODO 待补充 crate 的模块目录结构",
            1,
        )
        res_1 = parse_manual_text(broken_todo, repo_root=REPO_ROOT)
        self.assertTrue(
            any("RS-MOD-001" in e and "placeholder/TODO" in e for e in res_1.errors),
            res_1.errors,
        )

        # (2) False claim (`无需人工评审` / `已通过 Miri`) in pure manual rule body or Appendix.
        broken_fake_auto = self.real_manual.replace(
            "本条为纯人工评审规则；`rustc` 仅检查路径解析合法性",
            "本条已通过 Miri 并且无需人工评审",
            1,
        )
        res_2 = parse_manual_text(broken_fake_auto, repo_root=REPO_ROOT)
        self.assertTrue(
            any("RS-MOD-001" in e and ("Miri" in e or "无需人工" in e) for e in res_2.errors),
            res_2.errors,
        )

        # (3) Swapping RS-STR-001 Appendix `text-and-collections` for `retry-config::cli` while keeping `--doc`.
        row_str001 = re.compile(r"^(\|\s*`RS-STR-001`[^\n]*)$", re.MULTILINE)
        m_str001 = row_str001.search(self.real_manual)
        self.assertIsNotNone(m_str001)
        assert m_str001 is not None
        swapped_str001_row = m_str001.group(1).replace(
            "cargo +1.100.1 test --locked -p label-catalog --test text-and-collections",
            "cargo +1.100.1 test --locked -p retry-config --test cli",
        )
        broken_swap_target = self.real_manual.replace(m_str001.group(1), swapped_str001_row, 1)
        res_3 = parse_manual_text(broken_swap_target, repo_root=REPO_ROOT)
        self.assertTrue(
            any("Mapping RS-STR-001" in e and "do not exactly match" in e for e in res_3.errors),
            res_3.errors,
        )
        self.assertTrue(
            any("out of sync with formal rules" in e for e in res_3.errors),
            res_3.errors,
        )

        # (4) Swapping `label-catalog --doc` for `retry-config --doc` (package-scoped doctests must catch it!).
        swapped_doc_row = m_str001.group(1).replace(
            "cargo +1.100.1 test --locked -p label-catalog --doc",
            "cargo +1.100.1 test --locked -p retry-config --doc",
        )
        broken_swap_doc = self.real_manual.replace(m_str001.group(1), swapped_doc_row, 1)
        res_4 = parse_manual_text(broken_swap_doc, repo_root=REPO_ROOT)
        self.assertTrue(
            any(
                "Mapping RS-STR-001" in e
                and "rust_doctests:retry-config" in e
                and "rust_doctests:label-catalog" in e
                for e in res_4.errors
            ),
            res_4.errors,
        )

        # Also directly verify `_validate_verification_entry` emits distinct package-scoped doctest tokens.
        _, lc_doc_caps, lc_errs = _validate_verification_entry(
            "cargo +1.100.1 test --locked -p label-catalog --doc", REPO_ROOT
        )
        _, rc_doc_caps, rc_errs = _validate_verification_entry(
            "cargo +1.100.1 test --locked -p retry-config --doc", REPO_ROOT
        )
        self.assertEqual(lc_errs, [])
        self.assertEqual(rc_errs, [])
        self.assertEqual(lc_doc_caps, frozenset({"rust_doctests:label-catalog"}))
        self.assertEqual(rc_doc_caps, frozenset({"rust_doctests:retry-config"}))
        self.assertNotEqual(lc_doc_caps, rc_doc_caps)

        # (5) Hand-editing RS-TYPE-004 Appendix focus cell -> rejected by read-only generated Appendix drift check.
        row_type004 = re.compile(r"^(\|\s*`RS-TYPE-004`[^\n]*)$", re.MULTILINE)
        m_type004 = row_type004.search(self.real_manual)
        self.assertIsNotNone(m_type004)
        assert m_type004 is not None
        tampered_type004 = m_type004.group(1).replace(
            "non_exhaustive",
            "Builder与Typestate手工漂移",
        )
        broken_hand_edit = self.real_manual.replace(m_type004.group(1), tampered_type004, 1)
        res_5 = parse_manual_text(broken_hand_edit, repo_root=REPO_ROOT)
        self.assertTrue(
            any("Generated Appendix mapping table is out of sync" in e for e in res_5.errors),
            res_5.errors,
        )

        # (6) Changing formal rule level without regenerating Appendix -> rejected!
        broken_level = self.real_manual.replace(
            "- **规则 ID**：`RS-MOD-001`\n- **约束等级**：【推荐】",
            "- **规则 ID**：`RS-MOD-001`\n- **约束等级**：【强制】",
            1,
        )
        res_6 = parse_manual_text(broken_level, repo_root=REPO_ROOT)
        self.assertTrue(any("RS-MOD-001" in e and "level" in e for e in res_6.errors), res_6.errors)
        self.assertTrue(any("out of sync with formal rules" in e for e in res_6.errors), res_6.errors)

        # (7) Ghost rule ID injected into Appendix -> rejected!
        ghost_row = (
            "| `RS-GHOST-999` | 【推荐】 | `人工评审` | 审查不存在的幽灵规则 | "
            "无自动化门禁（纯人工评审） | 幽灵边界 |"
        )
        broken_ghost = self.real_manual.replace(
            "\n<!-- GENERATED:RULE_MAPPING_TABLE:END -->\n",
            f"\n{ghost_row}\n<!-- GENERATED:RULE_MAPPING_TABLE:END -->\n",
            1,
        )
        res_7 = parse_manual_text(broken_ghost, repo_root=REPO_ROOT)
        self.assertTrue(
            any("unknown/undefined rule ID 'RS-GHOST-999'" in e for e in res_7.errors),
            res_7.errors,
        )

    def test_p4_a_generator_drift_detection_read_only_check_and_idempotence(self) -> None:
        with tempfile.TemporaryDirectory(prefix="mrg-gen-test-") as tmp:
            temp_repo = Path(tmp) / "repo"
            _stage_minimal_generation_repo(temp_repo)

            # 1. Clean staged copy passes read-only check.
            checked, errs = check_generated_artifacts(temp_repo)
            self.assertEqual(errs, [], errs)
            self.assertEqual(checked, len(list((temp_repo / SITE_GUIDE_DIR).glob("*.md"))) +
                             len(list((temp_repo / SKILL_REFS_DIR).glob("*.md"))) + 9)

            # 2. Double generation is bit-for-bit idempotent (0 files updated on run 2).
            total1, written1, errs1 = write_generated_artifacts(temp_repo)
            self.assertEqual(errs1, [])
            self.assertEqual(total1, checked)
            self.assertEqual(written1, [])
            before_hashes = _snapshot_tree_hashes(temp_repo)

            total2, written2, errs2 = write_generated_artifacts(temp_repo)
            self.assertEqual(errs2, [])
            self.assertEqual(total2, checked)
            self.assertEqual(written2, [])
            self.assertEqual(_snapshot_tree_hashes(temp_repo), before_hashes)

            # 3. Mutating formal rule title without regenerating -> check fails AND is strictly read-only!
            manual_p = temp_repo / MANUAL_FILENAME
            orig_manual = manual_p.read_text(encoding="utf-8")
            manual_p.write_text(
                orig_manual.replace(
                    "### RS-MOD-001：按职责组织模块树与 `use` 导入，禁止无依据机械分层",
                    "### RS-MOD-001：临时漂移标题测试",
                    1,
                ),
                encoding="utf-8",
                newline="\n",
            )
            mutated_hashes = _snapshot_tree_hashes(temp_repo)
            _, drift_errs = check_generated_artifacts(temp_repo)
            self.assertTrue(
                any("ai/AGENTS.md" in e for e in drift_errs)
                and any("site/en/rule-reference.md" in e for e in drift_errs)
                and any("skills/modern-rust-guidelines/references/01-core-coding.md" in e for e in drift_errs)
                and any("site/guide/chapter-01.md" in e for e in drift_errs),
                drift_errs,
            )
            # Strictly read-only proof: no file modified on disk by check_generated_artifacts!
            self.assertEqual(_snapshot_tree_hashes(temp_repo), mutated_hashes)
            manual_p.write_text(orig_manual, encoding="utf-8", newline="\n")

            # 4. Missing EN translation, ghost EN rule ID, and forbidden duplicated SSOT key all fail!
            i18n_p = temp_repo / I18N_EN_REL_PATH
            orig_i18n_raw = i18n_p.read_text(encoding="utf-8")
            orig_i18n = json.loads(orig_i18n_raw)

            # 4a. Missing rule ID in EN i18n
            missing_en = json.loads(orig_i18n_raw)
            del missing_en["rules"]["RS-FMT-001"]
            i18n_p.write_text(json.dumps(missing_en, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            _, err_miss_en = check_generated_artifacts(temp_repo)
            self.assertTrue(any("missing English translation" in e and "RS-FMT-001" in e for e in err_miss_en), err_miss_en)

            # 4b. Ghost rule ID in EN i18n
            ghost_en = json.loads(orig_i18n_raw)
            ghost_en["rules"]["RS-GHOST-999"] = {"title": "Ghost rule", "summary": "Ghost summary text.", "exception": "None."}
            i18n_p.write_text(json.dumps(ghost_en, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            _, err_ghost_en = check_generated_artifacts(temp_repo)
            self.assertTrue(any("ghost/unknown rule ID" in e and "RS-GHOST-999" in e for e in err_ghost_en), err_ghost_en)

            # 4c. Forbidden duplicated SSOT metadata (`level`) inside EN i18n
            dup_ssot_en = json.loads(orig_i18n_raw)
            dup_ssot_en["rules"]["RS-FMT-001"]["level"] = "【推荐】"
            i18n_p.write_text(json.dumps(dup_ssot_en, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            _, err_dup_ssot = check_generated_artifacts(temp_repo)
            self.assertTrue(any("duplicates SSOT metadata key" in e and "level" in e for e in err_dup_ssot), err_dup_ssot)

            i18n_p.write_text(orig_i18n_raw, encoding="utf-8", newline="\n")
            self.assertEqual(orig_i18n["rules"]["RS-API-001"]["title"], "Choose error type representations based on caller recovery needs")

            # 5. Stale extra file left in managed generated dirs (`skills/.../references/` & `site/guide/`) fails!
            stray_skill = temp_repo / SKILL_REFS_DIR / "99-stale-ghost.md"
            stray_site = temp_repo / SITE_GUIDE_DIR / "chapter-99.md"
            stray_skill.write_text("# stale\n", encoding="utf-8")
            stray_site.write_text("# stale\n", encoding="utf-8")
            _, err_stray = check_generated_artifacts(temp_repo)
            self.assertTrue(any("99-stale-ghost.md" in e for e in err_stray), err_stray)
            self.assertTrue(any("chapter-99.md" in e for e in err_stray), err_stray)

            # Unknown files are conflicts, not a cleanup request.
            originals = _snapshot_tree_hashes(temp_repo)
            _, cleaned, clean_errs = write_generated_artifacts(temp_repo)
            self.assertFalse(cleaned)
            for stray in (stray_skill, stray_site):
                self.assertTrue(any(stray.name in e for e in clean_errs), clean_errs)
            self.assertEqual(_snapshot_tree_hashes(temp_repo), originals)

    def test_p4_c_configs_static_rejects_broken_templates(self) -> None:
        self.assertEqual(check_configs_static(REPO_ROOT), [])

        with tempfile.TemporaryDirectory(prefix="mrg-cfg-neg-") as tmp:
            temp_repo = Path(tmp) / "repo"
            shutil.copytree(REPO_ROOT / "configs", temp_repo / "configs")

            # 1. Missing workspace lint inheritance in member-inherit.toml
            member_p = temp_repo / "configs/cargo/member-inherit.toml"
            orig_member = member_p.read_text(encoding="utf-8")
            member_p.write_text(orig_member.replace("workspace = true", "workspace = false"), encoding="utf-8")
            errs_m = check_configs_static(temp_repo)
            self.assertTrue(any("member-inherit.toml" in e for e in errs_m), errs_m)
            member_p.write_text(orig_member, encoding="utf-8")

            # 2. Enabling `restriction = "deny"` in workspace-lints.toml
            ws_p = temp_repo / "configs/cargo/workspace-lints.toml"
            orig_ws = ws_p.read_text(encoding="utf-8")
            ws_p.write_text(orig_ws + 'restriction = "deny"\n', encoding="utf-8")
            errs_ws = check_configs_static(temp_repo)
            self.assertTrue(any("restriction" in e for e in errs_ws), errs_ws)
            ws_p.write_text(orig_ws, encoding="utf-8")

            # 3. Enabling Nightly unstable_features in rustfmt.toml
            fmt_p = temp_repo / "configs/rustfmt/rustfmt.toml"
            orig_fmt = fmt_p.read_text(encoding="utf-8")
            fmt_p.write_text(orig_fmt + "unstable_features = true\n", encoding="utf-8")
            errs_fmt = check_configs_static(temp_repo)
            self.assertTrue(any("unstable_features" in e for e in errs_fmt), errs_fmt)

    def test_p3_r1_06_stable_rustdoc_compile_fail_does_not_enforce_error_code(self) -> None:
        """Empirical regression for RS-TEST-002: on stable 1.85.0 & 1.100.1, `compile_fail,E0382`
        passes even when the snippet actually fails with an unrelated E0308 type mismatch."""

        snippet = (
            "/// ```compile_fail,E0382\n"
            "/// let wrong_type: u32 = \"not_a_number\";\n"
            "/// ```\n"
            "pub fn doc_demo() {}\n"
        )
        env = os.environ.copy()
        env["RUSTUP_AUTO_INSTALL"] = "0"
        with tempfile.TemporaryDirectory(prefix="mrg-rustdoc-obs-") as tmp:
            rs_file = Path(tmp) / "lib.rs"
            rs_file.write_text(snippet, encoding="utf-8", newline="\n")
            for tc in (EXPECTED_DEV_TOOLCHAIN, EXPECTED_MSRV_TOOLCHAIN):
                with self.subTest(toolchain=tc):
                    proc = subprocess.run(
                        ["rustdoc", f"+{tc}", "--edition=2024", "--test", str(rs_file)],
                        cwd=tmp,
                        env=env,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=60,
                        check=False,
                    )
                    self.assertEqual(
                        proc.returncode,
                        0,
                        f"Expected stable rustdoc +{tc} to pass compile_fail,E0382 on E0308 snippet "
                        f"(proving stable rustdoc does NOT check exact error codes): {proc.stdout}\n{proc.stderr}",
                    )


if __name__ == "__main__":
    unittest.main()
