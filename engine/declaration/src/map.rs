use derive_getters::Getters;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::nothing::Nothing;
use crate::augment::repeats::Repeats;
use crate::building::children::Children;
use crate::building::segments::Segments;
use crate::failure::failures::Failures;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;
use crate::reading::located::Located;
use crate::reference::references::References;

/// A mapping whose keys name things that exist elsewhere (0063).
#[derive(Debug, Getters)]
pub struct Map<Key: Declared, Value: Declared> {
    entries: Vec<(Key, Value)>,
    /// The mapping it was read from (0091).
    #[getter(skip)]
    place: Place,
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
        failures.into_result().map(|()| Self {
            entries,
            place: context.place(yaml),
        })
    }
}

impl<Key: Declared, Value: Declared> Located for Map<Key, Value> {
    fn place(&self) -> &Place {
        &self.place
    }
}

impl<Key: Declared, Value: Declared> Augmentable for Map<Key, Value> {
    type Addition = Nothing;
    type AdditionField = Option<Self::Addition>;
}

impl<'d, Builder, Key, Value> Children<'d, Builder> for Map<Key, Value>
where
    Key: Declared + Children<'d, Builder>,
    Value: Declared + Children<'d, Builder>,
{
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        for (key, value) in &self.entries {
            key.build_children(builder, at);
            value.build_children(builder, at);
        }
    }
}

impl<Resolver, Key, Value> References<Resolver> for Map<Key, Value>
where
    Key: Declared + References<Resolver>,
    Value: Declared + References<Resolver>,
{
    fn resolve_references(&self, resolver: &mut Resolver) {
        for (key, value) in &self.entries {
            key.resolve_references(resolver);
            value.resolve_references(resolver);
        }
    }
}

/// A value: written twice when both write it.
impl<Key: Declared, Value: Declared> Repeats for Map<Key, Value> {
    fn find_repeated<'a>(&'a self, _earlier: &Self, found: &mut Vec<&'a Place>) {
        crate::augment::repeats::find_value(self, found);
    }
}
