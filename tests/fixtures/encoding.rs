pub(crate) fn load() -> serde_json::Value {
    let fixture: serde_json::Value = serde_json::from_str(include_str!("encoding-v3.json"))
        .expect("valid encoding fixture JSON");
    assert_eq!(fixture["schema_version"], 3);
    fixture
}
