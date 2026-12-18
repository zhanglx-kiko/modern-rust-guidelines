"""Verification constants and shared baseline contracts for Modern Rust Guidelines."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

MANUAL_FILENAME = "现代 Rust 开发手册（凌霄版）.md"
EXPECTED_MANUAL_VERSION = "0.1.0-dev"
EXPECTED_LICENSE = "Apache-2.0"
# SHA-256 digest of the verified canonical Apache License 2.0 text stored in root LICENSE
# (201 lines, 11357 bytes, UTF-8 without BOM, LF). Any intentional change to LICENSE
# requires explicit maintainer approval and updating this baseline digest deliberately.
EXPECTED_APACHE_2_LICENSE_SHA256 = (
    "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4"
)
EXPECTED_DEV_TOOLCHAIN = "1.100.1"
EXPECTED_MSRV_TOOLCHAIN = "1.85.0"
EXPECTED_MSRV_DECLARATION = "1.85"
EXPECTED_EDITION = "2024"
EXPECTED_RESOLVER = "3"

REQUIRED_WORKSPACE_MEMBERS: tuple[str, ...] = (
    "examples/retry-config",
    "examples/label-catalog",
    "examples/quota-ledger",
    "examples/state-gate",
)

ECOSYSTEM_MANIFEST = "ecosystem/Cargo.toml"
REQUIRED_ECOSYSTEM_MEMBERS: tuple[str, ...] = (
    "async-lifecycle",
    "serde-contract",
)

REQUIRED_RULE_IDS: tuple[str, ...] = (
    "RS-OWN-001",
    "RS-OWN-002",
    "RS-OWN-003",
    "RS-OWN-004",
    "RS-OWN-005",
    "RS-ERR-001",
    "RS-ERR-002",
    "RS-API-001",
    "RS-AGT-001",
    "RS-NUM-001",
    "RS-NUM-002",
)

EXPECTED_RULE_LEVELS: dict[str, str] = {
    "RS-OWN-001": "【推荐】",
    "RS-OWN-002": "【推荐】",
    "RS-OWN-003": "【强制】",
    "RS-OWN-004": "【推荐】",
    "RS-OWN-005": "【推荐】",
    "RS-ERR-001": "【强制】",
    "RS-ERR-002": "【强制】",
    "RS-API-001": "【参考】",
    "RS-AGT-001": "【强制】",
    "RS-NUM-001": "【推荐】",
    "RS-NUM-002": "【强制】",
}

# Append-only allocation high-water marks for the initial contiguous ID ranges.
# Move retired IDs to RETIRED_RULE_IDS with an explanation, never close gaps by renumbering.
RETIRED_RULE_IDS: frozenset[str] = frozenset()
ALLOCATED_IDS = frozenset(
    f"RS-{domain}-{number:03}"
    for domain, last in {
        "AGT": 12,
        "API": 4,
        "ASYNC": 8,
        "CARGO": 4,
        "COL": 1,
        "CON": 4,
        "DB": 2,
        "ERR": 5,
        "FFI": 4,
        "FMT": 2,
        "ITER": 2,
        "MACRO": 3,
        "MEM": 3,
        "MOD": 2,
        "NUM": 4,
        "OBS": 3,
        "OWN": 5,
        "PERF": 3,
        "RES": 4,
        "SER": 1,
        "STR": 2,
        "TEST": 4,
        "TRAIT": 4,
        "TYPE": 4,
        "UNSAFE": 4,
        "WEB": 1,
    }.items()
    for number in range(1, last + 1)
)

# Exact fixture directories backing each diagnostic verification capability.
# If any backing fixture is deleted from disk, `--diagnostics` will no longer grant
# that capability during static manual/rule contract validation.
DIAGNOSTIC_CAPABILITY_FIXTURES: dict[str, tuple[str, ...]] = {
    "ownership_move_diagnostics": (
        "fixtures/ownership/ok_borrow_read",
        "fixtures/ownership/err_move_use_after_move",
    ),
    "ownership_borrow_conflict_diagnostics": (
        "fixtures/ownership/ok_borrow_then_update",
        "fixtures/ownership/err_conflicting_borrow",
    ),
    "ownership_local_ref_diagnostics": (
        "fixtures/ownership/ok_return_owned_or_borrowed",
        "fixtures/ownership/err_return_local_reference",
    ),
    "ownership_lifetime_diagnostics": (
        "fixtures/ownership/ok_independent_key_lifetime",
        "fixtures/ownership/err_overconstrained_key_lifetime",
    ),
    "clippy_diagnostics": (
        "fixtures/error_handling/ok_result_propagation",
        "fixtures/error_handling/err_unwrap_used",
        "fixtures/error_handling/err_expect_used",
    ),
    "semantic_counterexample": (
        "fixtures/semantic/bad_default_fallback",
    ),
}

CORE_VERIFY_PHASE_FLAGS: tuple[str, ...] = (
    "--rules",
    "--generated",
    "--configs",
    "--workspace",
    "--diagnostics",
    "--self-tests",
    "--msrv",
)
VERIFY_PHASE_FLAGS = frozenset(
    {
        "--rules",
        "--generated",
        "--configs",
        "--workspace",
        "--diagnostics",
        "--self-tests",
        "--msrv",
        "--ecosystem",
        "--site",
    }
)
VERIFY_LIST_FLAGS = frozenset({"--list-rules", "--json"})
VERIFY_CLI_FLAGS = VERIFY_PHASE_FLAGS | VERIFY_LIST_FLAGS


@dataclass(frozen=True)
class RequiredRustTestTarget:
    """Single source of engineering truth for required Rust integration test targets."""

    package: str
    member_dir: str
    target_name: str
    rel_src_path: str
    capability: str
    verify_release: bool = False
    release_capability: str | None = None

    @property
    def pkg_rel_src_path(self) -> str:
        prefix = self.member_dir.rstrip("/") + "/"
        if self.rel_src_path.startswith(prefix):
            return self.rel_src_path[len(prefix) :]
        return self.rel_src_path

    def capability_for_profile(self, *, release_mode: bool) -> str:
        """Return the exact capability token for executing this target in debug or release."""
        if not release_mode:
            return self.capability
        if self.verify_release and self.release_capability:
            return self.release_capability
        return f"{self.capability}_release"


def scheduled_required_rust_test_runs(
    targets: Sequence[RequiredRustTestTarget] | None = None,
) -> tuple[tuple[RequiredRustTestTarget, bool], ...]:
    """Single source of truth for the `(target, release_mode)` runs scheduled by the unified runner.

    Targets with `verify_release=False` are scheduled ONLY in Cargo's default `test`/`dev` profile,
    preventing unified verification from claiming unexecuted release capabilities (P3-FIX-01).
    """

    selected = REQUIRED_RUST_TEST_TARGETS if targets is None else targets
    runs: list[tuple[RequiredRustTestTarget, bool]] = []
    for spec in selected:
        runs.append((spec, False))
        if spec.verify_release:
            runs.append((spec, True))
    return tuple(runs)


REQUIRED_RUST_TEST_TARGETS: tuple[RequiredRustTestTarget, ...] = (
    RequiredRustTestTarget(
        package="retry-config",
        member_dir="examples/retry-config",
        target_name="contract",
        rel_src_path="examples/retry-config/tests/contract.rs",
        capability="rust_contract_tests",
    ),
    RequiredRustTestTarget(
        package="retry-config",
        member_dir="examples/retry-config",
        target_name="cli",
        rel_src_path="examples/retry-config/tests/cli.rs",
        capability="rust_cli_tests",
    ),
    RequiredRustTestTarget(
        package="label-catalog",
        member_dir="examples/label-catalog",
        target_name="ownership",
        rel_src_path="examples/label-catalog/tests/ownership.rs",
        capability="rust_ownership_tests",
    ),
    RequiredRustTestTarget(
        package="label-catalog",
        member_dir="examples/label-catalog",
        target_name="text-and-collections",
        rel_src_path="examples/label-catalog/tests/text-and-collections.rs",
        capability="rust_text_collection_tests",
    ),
    RequiredRustTestTarget(
        package="quota-ledger",
        member_dir="examples/quota-ledger",
        target_name="numeric-conversion",
        rel_src_path="examples/quota-ledger/tests/numeric-conversion.rs",
        capability="rust_numeric_conversion_debug_tests",
        verify_release=True,
        release_capability="rust_numeric_conversion_release_tests",
    ),
    RequiredRustTestTarget(
        package="quota-ledger",
        member_dir="examples/quota-ledger",
        target_name="numeric-overflow",
        rel_src_path="examples/quota-ledger/tests/numeric-overflow.rs",
        capability="rust_numeric_overflow_debug_tests",
        verify_release=True,
        release_capability="rust_numeric_overflow_release_tests",
    ),
    RequiredRustTestTarget(
        package="state-gate",
        member_dir="examples/state-gate",
        target_name="concurrency",
        rel_src_path="examples/state-gate/tests/concurrency.rs",
        capability="rust_concurrency_resource_tests",
    ),
)

REQUIRED_ECOSYSTEM_TEST_TARGETS: tuple[RequiredRustTestTarget, ...] = (
    RequiredRustTestTarget(
        package="async-lifecycle",
        member_dir="ecosystem/async-lifecycle",
        target_name="async-lifecycle",
        rel_src_path="ecosystem/async-lifecycle/tests/async-lifecycle.rs",
        capability="ecosystem_async_lifecycle_tests",
    ),
    RequiredRustTestTarget(
        package="serde-contract",
        member_dir="ecosystem/serde-contract",
        target_name="serde-contract",
        rel_src_path="ecosystem/serde-contract/tests/serde-contract.rs",
        capability="ecosystem_serde_contract_tests",
    ),
)

KNOWN_WORKSPACE_PACKAGES = frozenset({t.package for t in REQUIRED_RUST_TEST_TARGETS})
KNOWN_ECOSYSTEM_PACKAGES = frozenset({t.package for t in REQUIRED_ECOSYSTEM_TEST_TARGETS})
KNOWN_BIN_PACKAGES = frozenset({"retry-config"})
KNOWN_INTEGRATION_TESTS: dict[str, frozenset[str]] = {
    pkg: frozenset(t.target_name for t in REQUIRED_RUST_TEST_TARGETS if t.package == pkg)
    for pkg in KNOWN_WORKSPACE_PACKAGES
}
KNOWN_ECOSYSTEM_INTEGRATION_TESTS: dict[str, frozenset[str]] = {
    pkg: frozenset(t.target_name for t in REQUIRED_ECOSYSTEM_TEST_TARGETS if t.package == pkg)
    for pkg in KNOWN_ECOSYSTEM_PACKAGES
}


def doctest_capability(
    package: str,
    *,
    release_mode: bool = False,
    msrv: bool = False,
    ecosystem: bool = False,
) -> str:
    """Return a package-scoped doctest capability token so cross-package swaps are rejected."""

    prefix = "ecosystem" if ecosystem else ("msrv" if msrv else "rust")
    if ecosystem and msrv:
        prefix = "ecosystem_msrv"
    if release_mode:
        return f"{prefix}_doctests_release:{package}"
    return f"{prefix}_doctests:{package}"


def unit_test_capability(
    package: str,
    *,
    release_mode: bool = False,
    msrv: bool = False,
    ecosystem: bool = False,
) -> str:
    """Return a package-scoped unit-test capability token."""

    prefix = "ecosystem" if ecosystem else ("msrv" if msrv else "rust")
    if ecosystem and msrv:
        prefix = "ecosystem_msrv"
    if release_mode:
        return f"{prefix}_unit_tests_release:{package}"
    return f"{prefix}_unit_tests:{package}"


def validate_verify_cli_flags(flags: Sequence[str]) -> list[str]:
    """Validate `scripts/verify.py` CLI flag combinations shared by real CLI and manual parser."""

    errors: list[str] = []
    unknown = [f for f in flags if f not in VERIFY_CLI_FLAGS]
    if unknown:
        errors.append(f"unknown scripts/verify.py flag(s) {unknown}")

    seen: set[str] = set()
    duplicates: list[str] = []
    for fl in flags:
        if fl in seen and fl not in duplicates:
            duplicates.append(fl)
        seen.add(fl)
    if duplicates:
        errors.append(f"duplicate flag(s) {duplicates} in scripts/verify.py command")

    flag_set = set(flags)
    if "--json" in flag_set and "--list-rules" not in flag_set:
        errors.append("'--json' can only be used together with '--list-rules'")
    if "--list-rules" in flag_set and (flag_set & VERIFY_PHASE_FLAGS):
        conflicting = sorted(flag_set & VERIFY_PHASE_FLAGS)
        errors.append(
            f"'--list-rules' cannot be combined with verification phase flag(s): {conflicting}"
        )
    return errors


# Authoritative fixture package & target expectations:
# (rel_dir, package_name, lib_target_name, lib_rel_src, bin_target_name_or_none)
FIXTURE_PACKAGE_SPECS: tuple[tuple[str, str, str, str, str | None], ...] = (
    (
        "fixtures/ownership/ok_borrow_read",
        "fixture-ok-borrow-read",
        "fixture_ok_borrow_read",
        "src/lib.rs",
        None,
    ),
    (
        "fixtures/ownership/err_move_use_after_move",
        "fixture-err-move-use-after-move",
        "fixture_err_move_use_after_move",
        "src/lib.rs",
        None,
    ),
    (
        "fixtures/ownership/ok_borrow_then_update",
        "fixture-ok-borrow-then-update",
        "fixture_ok_borrow_then_update",
        "src/lib.rs",
        None,
    ),
    (
        "fixtures/ownership/err_conflicting_borrow",
        "fixture-err-conflicting-borrow",
        "fixture_err_conflicting_borrow",
        "src/lib.rs",
        None,
    ),
    (
        "fixtures/ownership/ok_return_owned_or_borrowed",
        "fixture-ok-return-owned-or-borrowed",
        "fixture_ok_return_owned_or_borrowed",
        "src/lib.rs",
        None,
    ),
    (
        "fixtures/ownership/err_return_local_reference",
        "fixture-err-return-local-reference",
        "fixture_err_return_local_reference",
        "src/lib.rs",
        None,
    ),
    (
        "fixtures/ownership/ok_independent_key_lifetime",
        "fixture-ok-independent-key-lifetime",
        "fixture_ok_independent_key_lifetime",
        "src/lib.rs",
        None,
    ),
    (
        "fixtures/ownership/err_overconstrained_key_lifetime",
        "fixture-err-overconstrained-key-lifetime",
        "fixture_err_overconstrained_key_lifetime",
        "src/lib.rs",
        None,
    ),
    (
        "fixtures/error_handling/ok_result_propagation",
        "fixture-ok-result-propagation",
        "fixture_ok_result_propagation",
        "src/lib.rs",
        None,
    ),
    (
        "fixtures/error_handling/err_unwrap_used",
        "fixture-err-unwrap-used",
        "fixture_err_unwrap_used",
        "src/lib.rs",
        None,
    ),
    (
        "fixtures/error_handling/err_expect_used",
        "fixture-err-expect-used",
        "fixture_err_expect_used",
        "src/lib.rs",
        None,
    ),
    (
        "fixtures/semantic/bad_default_fallback",
        "fixture-bad-default-fallback",
        "fixture_bad_default_fallback",
        "src/lib.rs",
        "fixture-bad-default-fallback",
    ),
)

# Contract of each automated rule, separate from the wider capabilities of a command.
_ROOT_TESTS = frozenset(
    {s.capability for s in REQUIRED_RUST_TEST_TARGETS}
    | {unit_test_capability(p) for p in KNOWN_WORKSPACE_PACKAGES}
    | {doctest_capability(p) for p in KNOWN_WORKSPACE_PACKAGES}
)
_DUAL_SUITE = _ROOT_TESTS | {"msrv_compat"}
REQUIRED_RULE_CAPABILITIES: dict[str, frozenset[str]] = {
    "RS-FMT-001": frozenset({"workspace_clippy"}),
    "RS-FMT-002": frozenset({"format_check"}),
    "RS-NUM-001": frozenset({"rust_doctests:quota-ledger", "rust_numeric_conversion_debug_tests", "rust_numeric_conversion_release_tests"}),
    "RS-NUM-002": frozenset({"rust_doctests:quota-ledger", "rust_numeric_overflow_debug_tests", "rust_numeric_overflow_release_tests"}),
    "RS-NUM-003": frozenset({"rust_numeric_conversion_debug_tests"}),
    "RS-OWN-001": frozenset({"ownership_move_diagnostics"}),
    "RS-OWN-002": frozenset({"ownership_borrow_conflict_diagnostics"}),
    "RS-OWN-003": frozenset({"ownership_local_ref_diagnostics"}),
    "RS-OWN-004": frozenset({"ownership_lifetime_diagnostics", "rust_ownership_tests"}),
    "RS-OWN-005": frozenset({"rust_doctests:label-catalog", "rust_ownership_tests"}),
    "RS-STR-001": frozenset({"rust_doctests:label-catalog", "rust_text_collection_tests"}),
    "RS-STR-002": frozenset({"rust_cli_tests", "rust_text_collection_tests"}),
    "RS-COL-001": frozenset({"rust_text_collection_tests"}),
    "RS-ITER-001": frozenset({"rust_text_collection_tests"}),
    "RS-TYPE-001": frozenset({"rust_contract_tests", "rust_doctests:quota-ledger", "rust_doctests:retry-config", "rust_numeric_conversion_debug_tests", "rust_numeric_overflow_debug_tests"}),
    "RS-TRAIT-003": frozenset({"rust_numeric_conversion_debug_tests"}),
    "RS-ERR-001": frozenset({"rust_cli_tests", "rust_contract_tests", "semantic_counterexample"}),
    "RS-ERR-002": frozenset({"clippy_diagnostics", "lint_inheritance"}),
    "RS-ERR-004": frozenset({"rust_concurrency_resource_tests", "rust_contract_tests", "rust_numeric_conversion_debug_tests", "rust_numeric_overflow_debug_tests"}),
    "RS-RES-001": frozenset({"rust_concurrency_resource_tests", "rust_ownership_tests"}),
    "RS-RES-002": frozenset({"rust_ownership_tests"}),
    "RS-RES-003": frozenset({"rust_concurrency_resource_tests", "rust_doctests:state-gate"}),
    "RS-CON-001": frozenset({"rust_concurrency_resource_tests"}),
    "RS-CON-002": frozenset({"rust_concurrency_resource_tests", "rust_unit_tests:state-gate"}),
    "RS-CON-004": frozenset({"rust_concurrency_resource_tests"}),
    "RS-ASYNC-004": frozenset({"ecosystem_async_lifecycle_tests"}),
    "RS-ASYNC-006": frozenset({"ecosystem_async_lifecycle_tests"}),
    "RS-ASYNC-008": frozenset({"ecosystem_async_lifecycle_tests", "ecosystem_doctests:async-lifecycle"}),
    "RS-API-001": frozenset({"rust_contract_tests"}),
    "RS-CARGO-001": frozenset({"metadata_check", "msrv_compat"}),
    "RS-CARGO-002": frozenset({"lint_inheritance", "workspace_clippy"}),
    "RS-SER-001": frozenset({"ecosystem_doctests:serde-contract", "ecosystem_serde_contract_tests"}),
    "RS-TEST-001": _DUAL_SUITE,
    "RS-TEST-002": frozenset({"clippy_diagnostics", "ownership_borrow_conflict_diagnostics", "ownership_lifetime_diagnostics", "ownership_local_ref_diagnostics", "ownership_move_diagnostics"}),
    "RS-TEST-003": _DUAL_SUITE | {
        "rust_numeric_conversion_release_tests", "rust_numeric_overflow_release_tests", "verifier_self_tests",
    },
    "RS-AGT-001": frozenset({"semantic_counterexample", "verifier_self_tests"}),
}
