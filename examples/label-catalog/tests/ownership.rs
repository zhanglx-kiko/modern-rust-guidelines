#![forbid(unsafe_code)]

use std::cell::{Cell, RefCell};
use std::rc::Rc;

use label_catalog::LabelCatalog;

#[test]
fn empty_and_missing_keys_return_none() {
    let catalog = LabelCatalog::new();
    assert!(catalog.is_empty());
    assert_eq!(catalog.len(), 0);
    assert_eq!(catalog.lookup("missing"), None);
    assert_eq!(catalog.snapshot("missing"), None);
    assert_eq!(catalog.lookup(""), None);
    assert_eq!(catalog.snapshot(""), None);
}

#[test]
fn insert_update_and_multi_key_isolation_behave_per_contract() {
    let mut catalog = LabelCatalog::new();

    assert_eq!(
        catalog.insert(String::from("owner"), String::from("platform")),
        None
    );
    assert_eq!(
        catalog.insert(String::from("tier"), String::from("gold")),
        None
    );
    assert_eq!(catalog.len(), 2);
    assert_eq!(catalog.lookup("owner"), Some("platform"));
    assert_eq!(catalog.lookup("tier"), Some("gold"));

    // Updating an existing key returns the old value and does not disturb sibling keys.
    let replaced = catalog.insert(String::from("owner"), String::from("core-infra"));
    assert_eq!(replaced, Some(String::from("platform")));
    assert_eq!(catalog.len(), 2);
    assert_eq!(catalog.lookup("owner"), Some("core-infra"));
    assert_eq!(catalog.lookup("tier"), Some("gold"));
    assert_eq!(catalog.lookup("nonexistent"), None);
}

#[test]
fn lookup_decouples_query_lifetime_and_preserves_caller_owned_key() {
    let mut catalog = LabelCatalog::new();
    catalog.insert(String::from("service-primary"), String::from("payments"));

    // T05: Query argument lives only inside the inner block, yet returned &str remains valid.
    let borrowed_view: Option<&str> = {
        let ephemeral_key = format!("{}-{}", "service", "primary");
        catalog.lookup(&ephemeral_key)
    };
    assert_eq!(borrowed_view, Some("payments"));

    // T06: Looking up with &String does not consume the caller's owned String.
    let reusable_key = String::from("service-primary");
    let found = catalog.lookup(&reusable_key);
    assert_eq!(found, Some("payments"));
    assert_eq!(reusable_key, "service-primary");
    assert_eq!(reusable_key.len(), "service-primary".len());
}

#[test]
fn shared_borrow_read_followed_by_mutable_update_succeeds() {
    // T07: Finish reading from the shared borrow, extract an independent value, then mutate.
    let mut catalog = LabelCatalog::new();
    catalog.insert(String::from("release"), String::from("v1"));

    let previous_len = catalog.lookup("release").map_or(0, str::len);
    assert_eq!(previous_len, 2);

    let updated_value = format!("v2-after-len-{previous_len}");
    let old = catalog.insert(String::from("release"), updated_value);
    assert_eq!(old, Some(String::from("v1")));
    assert_eq!(catalog.lookup("release"), Some("v2-after-len-2"));
}

#[test]
fn independent_snapshot_survives_catalog_updates_and_catalog_drop() {
    // T08 & T09: Owned snapshots remain isolated across subsequent mutations and catalog drop.
    let surviving_snapshot = {
        let mut catalog = LabelCatalog::new();
        catalog.insert(String::from("channel"), String::from("canary"));

        let snap_before_update = catalog.snapshot("channel");
        assert_eq!(snap_before_update.as_deref(), Some("canary"));

        let replaced = catalog.insert(String::from("channel"), String::from("stable"));
        assert_eq!(replaced, Some(String::from("canary")));
        assert_eq!(catalog.lookup("channel"), Some("stable"));

        // Original snapshot stays at "canary" after the catalog is mutated.
        assert_eq!(snap_before_update.as_deref(), Some("canary"));

        // Catalog itself is dropped at the end of this block while snapshot is returned out.
        snap_before_update
    };

    assert_eq!(surviving_snapshot, Some(String::from("canary")));
}

#[test]
fn unicode_chinese_and_raw_string_contract_are_preserved_verbatim() {
    // T10 & T11: Exact UTF-8 preservation with no trimming, case-folding, or normalization.
    let mut catalog = LabelCatalog::new();
    catalog.insert(String::from("部署区域"), String::from("华东-可用区A"));
    catalog.insert(String::from("团队"), String::from("基础架构组"));
    catalog.insert(String::new(), String::new());
    catalog.insert(String::from("Key"), String::from("Upper"));
    catalog.insert(String::from("key"), String::from("lower"));
    catalog.insert(String::from(" key "), String::from("spaced"));

    assert_eq!(catalog.len(), 6);
    assert_eq!(catalog.lookup("部署区域"), Some("华东-可用区A"));
    assert_eq!(catalog.lookup("团队"), Some("基础架构组"));
    assert_eq!(catalog.lookup(""), Some(""));
    assert_eq!(catalog.lookup("Key"), Some("Upper"));
    assert_eq!(catalog.lookup("key"), Some("lower"));
    assert_eq!(catalog.lookup(" key "), Some("spaced"));
    assert_eq!(catalog.lookup("KEY"), None);
    assert_eq!(catalog.lookup("部署区域 "), None);

    // Updating one Unicode key leaves other Unicode keys intact.
    let old_region = catalog.insert(String::from("部署区域"), String::from("华北-可用区B"));
    assert_eq!(old_region, Some(String::from("华东-可用区A")));
    assert_eq!(catalog.lookup("部署区域"), Some("华北-可用区B"));
    assert_eq!(catalog.lookup("团队"), Some("基础架构组"));
}

#[test]
fn shared_handle_rc_clone_observes_shared_allocation_and_updates() {
    // T13: Rc::clone duplicates the shared handle rather than creating an independent copy.
    let shared_label = Rc::new(String::from("shared-read-only"));
    let second_handle = Rc::clone(&shared_label);
    assert!(Rc::ptr_eq(&shared_label, &second_handle));
    assert_eq!(Rc::strong_count(&shared_label), 2);
    assert_eq!(second_handle.as_str(), "shared-read-only");

    // Shared mutable Cell: mutating through one handle is immediately observed through the clone.
    let revision_a = Rc::new(Cell::new(1u32));
    let revision_b = Rc::clone(&revision_a);
    assert!(Rc::ptr_eq(&revision_a, &revision_b));
    assert_eq!(revision_b.get(), 1);

    revision_a.set(42);
    assert_eq!(revision_a.get(), 42);
    assert_eq!(revision_b.get(), 42);
}

#[test]
fn derived_clone_with_shared_fields_keeps_sharing_inner_state_unlike_owned_snapshot() {
    // T14 + RS-OWN-005 counterexample (test-internal only, never exposed as public API):
    // #[derive(Clone)] clones each field according to its own Clone impl.
    #[derive(Clone)]
    struct MixedCatalogHandle {
        owned_tag: String,
        shared_revision: Rc<Cell<u32>>,
        shared_active_value: Rc<RefCell<String>>,
    }

    let original = MixedCatalogHandle {
        owned_tag: String::from("tag-v1"),
        shared_revision: Rc::new(Cell::new(1)),
        shared_active_value: Rc::new(RefCell::new(String::from("canary"))),
    };
    let cloned_handle = original.clone();

    // 1. Owned String field is independent after Clone.
    let mut updated_original = original;
    updated_original.owned_tag.push_str("-edited");
    assert_eq!(updated_original.owned_tag, "tag-v1-edited");
    assert_eq!(cloned_handle.owned_tag, "tag-v1");

    // 2. Shared Rc fields still point to the exact same underlying state after derived Clone.
    assert!(Rc::ptr_eq(
        &updated_original.shared_revision,
        &cloned_handle.shared_revision
    ));
    assert!(Rc::ptr_eq(
        &updated_original.shared_active_value,
        &cloned_handle.shared_active_value
    ));

    updated_original.shared_revision.set(2);
    assert_eq!(cloned_handle.shared_revision.get(), 2);

    // Counterexample: treating `cloned_handle` as an immutable historical snapshot fails the
    // isolation expectation because mutating through `updated_original` changes `cloned_handle` too.
    let mut borrow_res = updated_original.shared_active_value.try_borrow_mut();
    assert!(borrow_res.is_ok());
    if let Ok(ref mut guard) = borrow_res {
        guard.clear();
        guard.push_str("production");
    }
    drop(borrow_res);

    let observed_via_clone = cloned_handle
        .shared_active_value
        .try_borrow()
        .ok()
        .map(|s| s.clone());
    assert_eq!(observed_via_clone.as_deref(), Some("production"));
    assert_ne!(observed_via_clone.as_deref(), Some("canary"));

    // Contrast: LabelCatalog::snapshot produces a genuinely isolated historical value.
    let mut catalog = LabelCatalog::new();
    catalog.insert(String::from("env"), String::from("canary"));
    let real_snapshot = catalog.snapshot("env");
    catalog.insert(String::from("env"), String::from("production"));
    assert_eq!(real_snapshot.as_deref(), Some("canary"));
    assert_eq!(catalog.lookup("env"), Some("production"));
}
