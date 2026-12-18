#![forbid(unsafe_code)]

use std::error::Error;

use retry_config::RetryConfigError;
use serde_contract::{
    PatchError, PatchField, RetryPolicyPatch, RetryPolicyState, parse_compatible_api_request,
    parse_strict_file_config,
};

#[test]
fn strict_file_config_validates_bounds_and_rejects_missing_null_wrong_type_and_unknown_fields() {
    // 1. Valid strict config + round-trip serialization
    let ok_cfg = match parse_strict_file_config(r#"{"max_retries": 0, "label": "prod"}"#) {
        Ok(c) => c,
        Err(e) => panic!("valid strict config rejected: {e}"),
    };
    assert_eq!(ok_cfg.max_retries().get(), 0);
    assert_eq!(ok_cfg.label(), Some("prod"));

    let serialized = match serde_json::to_string(&ok_cfg) {
        Ok(s) => s,
        Err(e) => panic!("serialization failed: {e}"),
    };
    let round_tripped = match parse_strict_file_config(&serialized) {
        Ok(c) => c,
        Err(e) => panic!("round-trip deserialization failed: {e}"),
    };
    assert_eq!(round_tripped, ok_cfg);

    // 2. Missing required field -> rejected (no silent default)
    assert!(parse_strict_file_config(r#"{"label": "prod"}"#).is_err());

    // 3. Explicit null on required u8 field -> rejected
    assert!(parse_strict_file_config(r#"{"max_retries": null}"#).is_err());

    // 4. Wrong JSON type (string instead of integer) -> rejected
    assert!(parse_strict_file_config(r#"{"max_retries": "5"}"#).is_err());

    // 5. Out-of-range domain value (> 10) -> rejected by TryFrom
    let range_err = parse_strict_file_config(r#"{"max_retries": 11}"#);
    assert!(range_err.is_err());
    if let Err(err) = range_err {
        assert!(
            err.to_string().contains("0..=10"),
            "unexpected error: {err}"
        );
    }

    // 6. Unknown / misspelled field -> rejected by #[serde(deny_unknown_fields)]
    let unknown_err = parse_strict_file_config(r#"{"max_retries": 4, "max_retires": 9}"#);
    assert!(unknown_err.is_err());
    if let Err(err) = unknown_err {
        assert!(
            err.to_string().contains("unknown field"),
            "unexpected error: {err}"
        );
    }
}

#[test]
fn compatible_api_request_ignores_unknown_fields_while_preserving_required_validation() {
    // Unknown additive field from newer client is accepted (forward-compatible protocol)
    let ok_req =
        match parse_compatible_api_request(r#"{"max_retries": 7, "future_trace_flag": true}"#) {
            Ok(r) => r,
            Err(e) => panic!("forward-compatible payload rejected: {e}"),
        };
    assert_eq!(ok_req.max_retries().get(), 7);
    assert_eq!(ok_req.note(), None);

    // Optional field omitted is skipped on serialization and round-trips cleanly
    let json = match serde_json::to_string(&ok_req) {
        Ok(s) => s,
        Err(e) => panic!("serialization failed: {e}"),
    };
    assert!(!json.contains("note"));
    assert_eq!(parse_compatible_api_request(&json).ok(), Some(ok_req));

    // Missing required field or out-of-range value is still strictly rejected
    assert!(parse_compatible_api_request(r#"{"note": "only note"}"#).is_err());
    assert!(parse_compatible_api_request(r#"{"max_retries": 99}"#).is_err());
}

#[test]
fn three_state_patch_distinguishes_absent_explicit_null_and_explicit_value() {
    // Case A: omitted fields -> PatchField::Absent -> preserves existing state
    let empty_patch: RetryPolicyPatch = match serde_json::from_str(r#"{}"#) {
        Ok(p) => p,
        Err(e) => panic!("empty PATCH object failed: {e}"),
    };
    assert_eq!(empty_patch.max_retries, PatchField::Absent);
    assert_eq!(empty_patch.label, PatchField::Absent);

    let mut state = RetryPolicyState::default();
    assert_eq!(state.apply_patch(empty_patch), Ok(()));
    assert_eq!(state.max_retries(), 3);
    assert_eq!(state.label(), Some("default-policy"));

    // Case B: explicit JSON null on nullable `label` clears it while omitted `max_retries` stays unchanged
    let clear_label_patch: RetryPolicyPatch = match serde_json::from_str(r#"{"label": null}"#) {
        Ok(p) => p,
        Err(e) => panic!("null label PATCH failed: {e}"),
    };
    assert_eq!(clear_label_patch.max_retries, PatchField::Absent);
    assert_eq!(clear_label_patch.label, PatchField::Null);
    assert_eq!(state.apply_patch(clear_label_patch), Ok(()));
    assert_eq!(state.max_retries(), 3);
    assert_eq!(state.label(), None);

    // Case C: explicit values update both fields atomically
    let set_both_patch: RetryPolicyPatch =
        match serde_json::from_str(r#"{"max_retries": 8, "label": "canary"}"#) {
            Ok(p) => p,
            Err(e) => panic!("explicit value PATCH failed: {e}"),
        };
    assert_eq!(set_both_patch.max_retries, PatchField::Value(8));
    assert_eq!(
        set_both_patch.label,
        PatchField::Value(String::from("canary"))
    );
    assert_eq!(state.apply_patch(set_both_patch), Ok(()));
    assert_eq!(state.max_retries(), 8);
    assert_eq!(state.label(), Some("canary"));
}

#[test]
fn invalid_patch_preserves_prior_state_atomically_and_exposes_error_source() {
    let mut state = RetryPolicyState::default();
    let valid: RetryPolicyPatch = match serde_json::from_str(r#"{"max_retries": 6, "label": "v1"}"#)
    {
        Ok(p) => p,
        Err(e) => panic!("valid PATCH failed: {e}"),
    };
    assert_eq!(state.apply_patch(valid), Ok(()));

    // 1. Explicit null on non-nullable `max_retries` fails and does NOT clear `label`
    let null_retries: RetryPolicyPatch =
        match serde_json::from_str(r#"{"max_retries": null, "label": null}"#) {
            Ok(p) => p,
            Err(e) => panic!("parse failed: {e}"),
        };
    assert_eq!(
        state.apply_patch(null_retries),
        Err(PatchError::NullNotAllowed("max_retries"))
    );
    assert_eq!(state.max_retries(), 6);
    assert_eq!(state.label(), Some("v1"));

    // 2. Valid `max_retries` paired with invalid blank `label` fails atomically (retries stay 6!)
    let bad_label: RetryPolicyPatch =
        match serde_json::from_str(r#"{"max_retries": 9, "label": "   "}"#) {
            Ok(p) => p,
            Err(e) => panic!("parse failed: {e}"),
        };
    assert_eq!(state.apply_patch(bad_label), Err(PatchError::EmptyLabel));
    assert_eq!(state.max_retries(), 6);
    assert_eq!(state.label(), Some("v1"));

    // 3. Out-of-range `max_retries` returns PatchError::Domain with non-empty Error::source()
    let out_of_range: RetryPolicyPatch =
        match serde_json::from_str(r#"{"max_retries": 12, "label": "v2"}"#) {
            Ok(p) => p,
            Err(e) => panic!("parse failed: {e}"),
        };
    let err = state.apply_patch(out_of_range);
    assert_eq!(err, Err(PatchError::Domain(RetryConfigError::OutOfRange)));
    if let Err(patch_err) = err {
        assert!(patch_err.source().is_some());
    }
    assert_eq!(state.max_retries(), 6);
    assert_eq!(state.label(), Some("v1"));
}
