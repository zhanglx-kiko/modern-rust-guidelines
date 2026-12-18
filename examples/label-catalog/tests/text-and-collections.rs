#![forbid(unsafe_code)]

use std::borrow::Cow;
use std::collections::BTreeMap;

use label_catalog::{LabelCatalog, safe_utf8_prefix};

#[test]
fn utf8_multibyte_chinese_and_emoji_boundaries_are_handled_without_invalid_slicing() {
    let zh = "凌霄规范";
    assert_eq!(zh.len(), 12);
    assert_eq!(zh.chars().count(), 4);

    // Byte indices 1 and 2 fall inside the first 3-byte UTF-8 character '凌'.
    assert!(!zh.is_char_boundary(1));
    assert!(!zh.is_char_boundary(2));
    assert!(zh.is_char_boundary(3));
    assert_eq!(zh.get(0..1), None);
    assert_eq!(zh.get(0..3), Some("凌"));

    assert_eq!(safe_utf8_prefix(zh, 0), "");
    assert_eq!(safe_utf8_prefix(zh, 2), "");
    assert_eq!(safe_utf8_prefix(zh, 3), "凌");
    assert_eq!(safe_utf8_prefix(zh, 5), "凌");
    assert_eq!(safe_utf8_prefix(zh, 6), "凌霄");
    assert_eq!(safe_utf8_prefix(zh, 100), "凌霄规范");

    // 4-byte Unicode scalar value (emoji) + ASCII mix.
    let mixed = "a🚀中";
    assert_eq!(mixed.len(), 8);
    assert_eq!(mixed.chars().count(), 3);
    assert_eq!(safe_utf8_prefix(mixed, 1), "a");
    assert_eq!(safe_utf8_prefix(mixed, 4), "a");
    assert_eq!(safe_utf8_prefix(mixed, 5), "a🚀");
    assert_eq!(safe_utf8_prefix(mixed, 7), "a🚀");
    assert_eq!(safe_utf8_prefix(mixed, 8), "a🚀中");
}

#[test]
fn empty_string_and_missing_key_remain_distinct_and_verbatim_with_cow_view() {
    let mut catalog = LabelCatalog::new();
    catalog.insert(String::new(), String::from("explicit-empty-key"));
    catalog.insert(String::from("标签"), String::from("中文值"));
    catalog.insert(String::from(" 标签 "), String::from("保留空白"));

    assert_eq!(catalog.lookup(""), Some("explicit-empty-key"));
    assert_eq!(catalog.lookup("missing"), None);
    assert_eq!(catalog.lookup("标签"), Some("中文值"));
    assert_eq!(catalog.lookup(" 标签 "), Some("保留空白"));

    // Borrowed view via Cow avoids allocation when no transformation is needed.
    fn normalize_optional_prefix(raw: &str) -> Cow<'_, str> {
        if raw.starts_with("env:") {
            Cow::Borrowed(raw)
        } else {
            Cow::Owned(format!("env:{raw}"))
        }
    }

    assert!(matches!(
        normalize_optional_prefix("env:prod"),
        Cow::Borrowed("env:prod")
    ));
    assert_eq!(
        normalize_optional_prefix("prod"),
        Cow::<str>::Owned(String::from("env:prod"))
    );
}

#[test]
fn btreemap_catalog_iteration_is_deterministic_and_preserves_duplicate_key_update_semantics() {
    let mut catalog = LabelCatalog::new();
    assert_eq!(
        catalog.insert(String::from("z_region"), String::from("cn")),
        None
    );
    assert_eq!(
        catalog.insert(String::from("a_env"), String::from("dev")),
        None
    );
    assert_eq!(
        catalog.insert(String::from("m_tier"), String::from("gold")),
        None
    );

    // Updating an existing key returns previous value and preserves deterministic order.
    let replaced = catalog.insert(String::from("a_env"), String::from("prod"));
    assert_eq!(replaced, Some(String::from("dev")));

    let ordered: Vec<(&str, &str)> = catalog.iter().collect();
    assert_eq!(
        ordered,
        vec![("a_env", "prod"), ("m_tier", "gold"), ("z_region", "cn"),]
    );
}

#[test]
fn borrowing_mutable_and_consuming_iterators_preserve_ownership_and_lazy_short_circuiting() {
    let mut items = vec![
        String::from("alpha"),
        String::from("beta"),
        String::from("gamma"),
    ];

    // 1. Borrowing iteration (`iter`): leaves Vec intact.
    let total_bytes: usize = items.iter().map(String::len).sum();
    assert_eq!(total_bytes, 14);
    assert_eq!(items.len(), 3);

    // 2. Mutable iteration (`iter_mut`): updates in place without intermediate Vec allocation.
    for item in &mut items {
        item.make_ascii_uppercase();
    }
    assert_eq!(items, vec!["ALPHA", "BETA", "GAMMA"]);

    // 3. Lazy short-circuiting: stops visiting after first matching element.
    let mut visited = 0usize;
    let first_with_b = items
        .iter()
        .inspect(|_| visited += 1)
        .find(|s| s.starts_with('B'));
    assert_eq!(first_with_b.map(String::as_str), Some("BETA"));
    assert_eq!(visited, 2);

    // 4. Consuming iteration (`into_iter`): moves owned strings into a BTreeMap without cloning.
    let indexed: BTreeMap<usize, String> = items.into_iter().enumerate().collect();
    assert_eq!(indexed.get(&0).map(String::as_str), Some("ALPHA"));
    assert_eq!(indexed.get(&2).map(String::as_str), Some("GAMMA"));
}
