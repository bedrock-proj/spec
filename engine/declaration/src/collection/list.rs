use derive_visitor::{Drive, Event, Visitor};
use indexmap::IndexMap;
use indexmap::map::Entry as MapEntry;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::fragment::Fragment;
use crate::collection::Collection;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::reading::context::Context;
use crate::reading::fields::Fields;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;

/// A list whose items each have a `name`, or are fragments.
#[derive(Debug)]
pub struct List<Item: Declared> {
    items: IndexMap<String, Item>,
    fragments: Vec<Fragment<Item>>,
}

impl<Item: Declared> Collection for List<Item> {
    type Item = Item;
}

impl<Item: Declared> Augmentable for List<Item> {
    type Addition = Self;
}

impl<Item: Declared> Drive for List<Item> {
    fn drive<V: Visitor>(&self, visitor: &mut V) {
        visitor.visit(self, Event::Enter);
        self.items.values().for_each(|item| item.drive(visitor));
        self.fragments
            .iter()
            .for_each(|fragment| fragment.drive(visitor));
        visitor.visit(self, Event::Exit);
    }
}

impl<Item: Declared + FromYaml + FromFields> FromYaml for List<Item>
where
    Item::Addition: FromFields,
{
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let mut failures = Failures::default();
        let mut items = IndexMap::new();
        let mut fragments = Vec::new();
        for element in context.sequence(yaml)? {
            let Some(mut fields) = failures.keep(Fields::new(element, context)) else {
                continue;
            };
            if fields.has("augments") {
                let fragment = Fragment::read_required(&mut fields, context);
                if let Some(fragment) = failures.keep(fields.finish_with(fragment, context)) {
                    fragments.push(fragment);
                }
                continue;
            }
            let name = match fields.take("name") {
                Some(name) => context.untagged_scalar(name).map(|(text, _)| (text, name)),
                None => Err(Failure::at(element, context, Kind::MissingKey("name")).into()),
            };
            let item = Item::read_required(&mut fields, context);
            let item = fields.finish_with(item, context);
            let (Some((text, name)), Some(item)) = (failures.keep(name), failures.keep(item))
            else {
                continue;
            };
            match items.entry(text.to_owned()) {
                MapEntry::Vacant(entry) => {
                    entry.insert(item);
                }
                MapEntry::Occupied(_) => {
                    failures.push(Failure::at(name, context, Kind::Repeated(text.to_owned())));
                }
            }
        }
        failures.into_result().map(|()| Self { items, fragments })
    }
}
