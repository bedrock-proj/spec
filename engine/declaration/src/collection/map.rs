use derive_visitor::{Drive, Event, Visitor};
use indexmap::IndexMap;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::element::Element;
use crate::collection::Collection;
use crate::failure::failures::Failures;
use crate::reading::context::Context;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;

/// A mapping whose keys name its items.
#[derive(Debug)]
pub struct Map<Item: Declared> {
    items: IndexMap<String, Element<Item>>,
}

impl<Item: Declared> Collection for Map<Item> {
    type Item = Item;
}

impl<Item: Declared> Augmentable for Map<Item> {
    type Addition = Self;
}

impl<Item: Declared> Drive for Map<Item> {
    fn drive<V: Visitor>(&self, visitor: &mut V) {
        visitor.visit(self, Event::Enter);
        self.items.values().for_each(|item| item.drive(visitor));
        visitor.visit(self, Event::Exit);
    }
}

impl<Item: Declared + FromYaml> FromYaml for Map<Item>
where
    Item::Addition: FromFields,
{
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let mut failures = Failures::default();
        let mut items = IndexMap::new();
        for (key, value) in context.mapping(yaml)? {
            let name = failures.keep(context.untagged_scalar(key));
            let item = failures.keep(Element::read_yaml(value, context));
            if let (Some((name, _)), Some(item)) = (name, item) {
                items.insert(name.to_owned(), item);
            }
        }
        failures.into_result().map(|()| Self { items })
    }
}
