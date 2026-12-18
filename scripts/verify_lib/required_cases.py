"""Names that must actually pass. Keep stable, meaningful identities, never rustdoc line numbers."""

# Keys are repository-relative sources, including the workspace boundary.
REQUIRED_CASES = {
    "ecosystem/async-lifecycle/src/lib.rs": {
        "tests::zero_queue_or_concurrency_config_is_rejected",
        "tests::supervisor_failures_are_distinct",
    },
    "ecosystem/async-lifecycle/tests/async-lifecycle.rs": {
        "bounded_concurrency_and_mixed_outcomes_reconcile_on_graceful_shutdown",
        "bounded_queue_applies_backpressure_with_queue_full",
        "dropping_join_handle_detaches_task_rather_than_cancelling_it",
        "abort_handle_cancels_pending_task_and_handles_abort_vs_completion_race",
        "timeout_does_not_prove_remote_side_effect_never_happened",
        "explicit_cancel_shutdown_aborts_parked_workers_and_releases_resources",
        "regression_saturated_cancel",
        "regression_queued_cancel",
        "regression_batch_owns_accepted_work",
        "regression_queue_limit",
        "regression_worker_limit",
        "mixed_cancel_reconciles_exactly_once",
        "abandoned_runner_or_shutdown_requests_teardown",
    },
    "ecosystem/serde-contract/src/lib.rs": {
        "tests::default_policy_starts_at_retry_config_initial_default",
    },
    "ecosystem/serde-contract/tests/serde-contract.rs": {
        "strict_file_config_validates_bounds_and_rejects_missing_null_wrong_type_and_unknown_fields",
        "compatible_api_request_ignores_unknown_fields_while_preserving_required_validation",
        "three_state_patch_distinguishes_absent_explicit_null_and_explicit_value",
        "invalid_patch_preserves_prior_state_atomically_and_exposes_error_source",
    },
    "examples/label-catalog/src/lib.rs": {
        "tests::empty_catalog_starts_empty_and_returns_none",
        "tests::insert_and_update_preserve_previous_value_and_other_entries",
        "tests::verbatim_keys_distinguish_empty_case_and_whitespace",
    },
    "examples/label-catalog/tests/ownership.rs": {
        "empty_and_missing_keys_return_none",
        "insert_update_and_multi_key_isolation_behave_per_contract",
        "lookup_decouples_query_lifetime_and_preserves_caller_owned_key",
        "shared_borrow_read_followed_by_mutable_update_succeeds",
        "independent_snapshot_survives_catalog_updates_and_catalog_drop",
        "unicode_chinese_and_raw_string_contract_are_preserved_verbatim",
        "shared_handle_rc_clone_observes_shared_allocation_and_updates",
        "derived_clone_with_shared_fields_keeps_sharing_inner_state_unlike_owned_snapshot",
    },
    "examples/label-catalog/tests/text-and-collections.rs": {
        "utf8_multibyte_chinese_and_emoji_boundaries_are_handled_without_invalid_slicing",
        "empty_string_and_missing_key_remain_distinct_and_verbatim_with_cow_view",
        "btreemap_catalog_iteration_is_deterministic_and_preserves_duplicate_key_update_semantics",
        "borrowing_mutable_and_consuming_iterators_preserve_ownership_and_lazy_short_circuiting",
    },
    "examples/quota-ledger/src/lib.rs": {
        "tests::fresh_ledger_starts_at_zero_and_matches_limit",
        "tests::infallible_and_fallible_byte_count_conversions_enforce_bounds",
        "tests::whole_chunks_remaining_handles_valid_and_zero_divisors",
    },
    "examples/quota-ledger/tests/numeric-conversion.rs": {
        "infallible_widening_and_valid_boundary_conversions_preserve_exact_values",
        "signed_negative_inputs_are_rejected_and_preserve_ledger_state",
        "narrowing_from_u128_rejects_values_above_u64_max_instead_of_truncating",
        "platform_usize_conversion_enforces_exact_upper_bound_even_on_64bit_hosts",
        "counterexample_demonstrates_why_as_cast_truncates_and_reinterprets_bits",
        "conversion_error_variants_implement_display_and_std_error",
        "floating_point_special_values_and_total_cmp_boundaries_are_explicit",
    },
    "examples/quota-ledger/tests/numeric-overflow.rs": {
        "valid_accumulation_reaches_exact_limit_and_rejects_over_limit_without_mutating_state",
        "arithmetic_addition_overflow_returns_typed_error_and_preserves_state_in_debug_and_release",
        "repeated_chunk_multiplication_and_addition_overflow_preserve_prior_state",
        "alternating_failures_never_corrupt_last_committed_usage",
        "division_by_zero_and_signed_min_div_neg_one_boundaries_are_handled_explicitly",
        "explicit_overflow_strategies_match_distinct_domain_contracts",
        "overflow_error_variants_implement_display_and_std_error",
        "explicit_shift_apis_handle_bit_width_boundaries_distinctly_from_arithmetic_wrapping",
        "plain_shift_overflow_follows_effective_overflow_checks_without_assuming_debug_assertions",
        "counterexample_plain_wrapping_and_saturating_add_diverge_from_checked_quota_contract",
    },
    "examples/retry-config/src/lib.rs": {
        "tests::default_config_starts_at_three_and_retries_enabled",
        "tests::try_from_u8_enforces_upper_bound",
        "tests::parse_handles_huge_leading_zeros_and_overflow_without_panicking",
    },
    "examples/retry-config/tests/cli.rs": {
        "cli_accepts_valid_inputs_and_outputs_retries",
        "cli_rejects_invalid_inputs_with_exit_code_2_and_no_panic",
        "cli_reports_usage_error_for_missing_or_extra_arguments",
        "cli_handles_non_unicode_os_argument_without_panicking",
    },
    "examples/retry-config/tests/contract.rs": {
        "valid_inputs_parse_to_expected_values",
        "invalid_inputs_return_exact_error_categories_and_preserve_initial_state",
        "long_boundary_inputs_classify_format_before_range",
        "state_transitions_preserve_last_committed_value_not_initial_default",
        "failure_first_then_valid_retry_succeeds",
        "error_type_implements_display_and_std_error",
    },
    "examples/state-gate/src/lib.rs": {
        "tests::zero_capacity_is_rejected",
        "tests::raii_guard_releases_permit_and_close_checks_active_permits",
        "tests::counter_overflow_boundary_rejects_new_acquire_without_mutating_state",
        "tests::poisoned_mutex_is_surfaced_as_typed_lock_poisoned_error_without_public_test_hook",
        "tests::deterministic_counterexample_proves_old_split_state_race_cannot_happen_under_single_lock",
    },
    "examples/state-gate/tests/concurrency.rs": {
        "concurrent_threads_respect_capacity_invariant_and_reconcile_final_state_without_sleep",
        "concurrent_close_vs_explicit_release_never_returns_undercounted_summary",
        "concurrent_close_vs_raii_drop_never_returns_undercounted_summary",
        "concurrent_close_against_mixed_release_and_drop_workers_reconciles_exact_total",
        "raii_guard_releases_permit_when_worker_thread_panics_outside_lock",
        "gate_error_variants_implement_display_and_std_error",
    },
}

# Empty item denotes the crate-level example. Only registered packages require doctests.
REQUIRED_DOCS = {
    "examples/label-catalog/src/lib.rs": {"", "LabelCatalog::lookup", "LabelCatalog::snapshot", "safe_utf8_prefix"},
    "examples/quota-ledger/src/lib.rs": {"", "QuotaLedger::record_usage", "try_byte_count_to_usize"},
    "examples/retry-config/src/lib.rs": {"", "RetryConfig::update_from_str"},
    "examples/state-gate/src/lib.rs": {""},
    "ecosystem/async-lifecycle/src/lib.rs": {""},
    "ecosystem/serde-contract/src/lib.rs": {""},
}
