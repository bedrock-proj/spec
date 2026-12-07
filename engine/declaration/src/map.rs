use derive_visitor::Drive;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::nothing::Nothing;
use crate::failure::failures::Failures;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;

/// A mapping whose keys name things that exist elsewhere (0063).
#[derive(Debug, Drive)]
pub struct Map<Key: Declared, Value: Declared> {
    entries: Vec<(Key, Value)>,
}

impl<Key: Declared + FromYaml, Value: Declared + FromYaml> FromYaml for Map<Key, Value> {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let mut failures = Failures::default();
        let mut entries = Vec::new();
        for (key, value) in context.mapping(yaml)? {
            let key = failures.keep(Key::read_yaml(key, context));
            let value = failures.keep(Value::read_yaml(value, context));
            if let (Some(key), Some(value)) = (key, value) {
                entries.push((key, value));
            }
        }
        failures.into_result().map(|()| Self { entries })
    }
}

impl<Key: Declared, Value: Declared> Augmentable for Map<Key, Value> {
    type Addition = Nothing;
}
