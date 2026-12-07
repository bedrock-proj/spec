use derive_visitor::Drive;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::element::Element;
use crate::collection::Collection;
use crate::failure::failures::Failures;
use crate::reading::context::Context;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;

#[derive(Debug, Drive)]
pub struct OrderedList<Item: Declared> {
    items: Vec<Element<Item>>,
}

impl<Item: Declared> Collection for OrderedList<Item> {
    type Item = Item;
}

impl<Item: Declared> Augmentable for OrderedList<Item> {
    type Addition = Self;
}

impl<Item: Declared + FromYaml> FromYaml for OrderedList<Item>
where
    Item::Addition: FromFields,
{
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let mut failures = Failures::default();
        let items = context
            .sequence(yaml)?
            .iter()
            .filter_map(|item| failures.keep(Element::read_yaml(item, context)))
            .collect();
        failures.into_result().map(|()| Self { items })
    }
}
