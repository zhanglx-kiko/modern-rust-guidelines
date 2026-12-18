#!/usr/bin/env python3
"""Unified deterministic generator and read-only drift checker for Modern Rust Guidelines."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.verify_lib.generator import check_generated_artifacts, write_generated_artifacts


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description=(
            "Deterministically generate or verify all SSOT-derived artifacts "
            "(Appendix table, English rule reference, AI quick index, Agent Skill references, "
            "and VitePress Chinese guide chapters)."
        ),
        allow_abbrev=False,
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify all generated artifacts are up to date without modifying any files.",
    )
    args = parser.parse_args(argv)

    if args.check:
        checked, errors = check_generated_artifacts(REPO_ROOT)
        if errors:
            print(f"[FAIL] Generated artifacts drift check ({len(errors)} error(s)):", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            return 1
        print(f"[PASS] All {checked} SSOT-derived artifact(s) are strictly in sync.")
        return 0

    total, written, errors = write_generated_artifacts(REPO_ROOT)
    if errors:
        print(f"[FAIL] Generation aborted ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"[PASS] Generated/verified {total} SSOT-derived artifact(s) ({len(written)} updated).")
    for item in written:
        print(f"  - {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
