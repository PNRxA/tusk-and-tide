//! JSON <-> Variant. Integers stay integers, objects become String-keyed Dictionaries, null is nil.
use godot::prelude::*;
use serde_json::Value;

pub fn to_variant(v: &Value) -> Variant {
    match v {
        Value::Null => Variant::nil(),
        Value::Bool(b) => b.to_variant(),
        Value::Number(n) => n.as_i64().map_or_else(|| n.as_f64().unwrap_or(0.0).to_variant(), |i| i.to_variant()),
        Value::String(s) => GString::from(s.as_str()).to_variant(),
        Value::Array(a) => to_array(a).to_variant(),
        Value::Object(o) => to_dict(o).to_variant(),
    }
}

pub fn to_array(a: &[Value]) -> VarArray {
    a.iter().map(to_variant).collect()
}

pub fn to_dict(o: &serde_json::Map<String, Value>) -> VarDictionary {
    let mut d = VarDictionary::new();
    for (k, v) in o {
        d.set(&GString::from(k.as_str()).to_variant(), &to_variant(v));
    }
    d
}

/// Any serialisable value as a Dictionary (empty when it is not an object).
pub fn dict_of(v: &impl serde::Serialize) -> VarDictionary {
    serde_json::to_value(v).ok().and_then(|v| v.as_object().map(to_dict)).unwrap_or_default()
}

/// The JSON-like subset of Variant; everything else becomes its string form.
pub fn from_variant(v: &Variant) -> Value {
    match v.get_type() {
        VariantType::NIL => Value::Null,
        VariantType::BOOL => v.to::<bool>().into(),
        VariantType::INT => v.to::<i64>().into(),
        VariantType::FLOAT => v.to::<f64>().into(),
        VariantType::DICTIONARY => match v.try_to::<VarDictionary>() {
            Ok(d) => Value::Object(d.iter_shared().map(|(k, v)| (k.to_string(), from_variant(&v))).collect()),
            Err(_) => via_godot(v),
        },
        VariantType::ARRAY => match v.try_to::<VarArray>() {
            Ok(a) => Value::Array(a.iter_shared().map(|v| from_variant(&v)).collect()),
            Err(_) => via_godot(v),
        },
        VariantType::PACKED_INT32_ARRAY | VariantType::PACKED_INT64_ARRAY | VariantType::PACKED_STRING_ARRAY => via_godot(v),
        _ => v.to_string().into(),
    }
}

/// Typed and packed collections, through the engine's own JSON writer.
fn via_godot(v: &Variant) -> Value {
    serde_json::from_str(&godot::classes::Json::stringify(v).to_string()).unwrap_or(Value::Null)
}
