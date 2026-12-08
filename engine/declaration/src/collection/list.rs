use derive_getters::Getters;
use indexmap::IndexMap;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::element::Element;
use crate::augment::repeats::Repeats;
use crate::building::adds::Adds;
use crate::building::build::Build;
use crate::building::children::Children;
use crate::building::members::Members;
use crate::building::segments::Segments;
use crate::collection::Collection;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::fields::Fields;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;
use crate::reading::located::Located;
use crate::reference::references::References;
use crate::value::name::Name;

/// A list whose items each have a `name`, each read as its type or as its addition; an addition
/// keeps its name and is keyed by it, as an item is (0092). Each name keeps its place (0091).
#[derive(Debug, Getters)]
pub struct List<Item: Declared> {
    items: IndexMap<Name, Element<Item>>,
    /// The sequence it was read from (0091).
    place: Place,
}

impl<Item: Declared> Collection for List<Item> {
    type Item = Item;
}

impl<Item: Declared> Augmentable for List<Item> {
    type Addition = Self;
    type AdditionField = Option<Self::Addition>;
}

impl<'d, Builder, Item> Children<'d, Builder> for List<Item>
where
    Item: Declared,
    Element<Item>: Children<'d, Builder>,
{
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        for element in self.items.values() {
            element.build_children(builder, at);
        }
    }
}

/// Each item is handed to the builder as a member named by its `name`; an addition is told to the
/// builder at that member path, and what it adds is walked there (0048, 0092).
impl<'d, Builder, Item> Members<'d, Builder> for List<Item>
where
    Item: Declared,
    Item::Addition: Children<'d, Builder> + Located,
    Builder: Build<'d, Item> + Adds<'d>,
{
    fn build_members(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        for (name, element) in &self.items {
            let at = at.member(name.text(), name.place());
            match element {
                Element::Item(item) => builder.build(item, at),
                Element::Addition(addition) => builder.build_addition(addition, at),
            }
        }
    }
}

impl<Item: Declared + FromYaml + FromFields> FromYaml for List<Item>
where
    Item::Addition: FromFields,
{
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let mut failures = Failures::default();
        let mut items = IndexMap::new();
        for element in context.sequence(yaml)? {
            let Some(mut fields) = failures.keep(Fields::new(element, context)) else {
                continue;
            };
            let name = match fields.take("name") {
                Some(name) => Name::read_yaml(name, context),
                None => Err(Failure::at(element, context, Kind::MissingKey("name")).into()),
            };
            let item = if <Item as FromFields>::writes_required(&fields, context) {
                Item::read_required(&mut fields, context).map(Element::Item)
            } else {
                Item::Addition::read_required(&mut fields, context).map(Element::Addition)
            };
            let item = fields.finish_with(item, context);
            let (Some(name), Some(item)) = (failures.keep(name), failures.keep(item)) else {
                continue;
            };
            if items.contains_key(&name) {
                failures.push(Failure::new(
                    Kind::Repeated(name.text().clone()),
                    Some(name.place().clone()),
                ));
            } else {
                items.insert(name, item);
            }
        }
        failures.into_result().map(|()| Self {
            items,
            place: context.place(yaml),
        })
    }
}

impl<Item: Declared> Located for List<Item> {
    fn place(&self) -> &Place {
        &self.place
    }
}

impl<Resolver, Item> References<Resolver> for List<Item>
where
    Item: Declared,
    Element<Item>: References<Resolver>,
{
    fn resolve_references(&self, resolver: &mut Resolver) {
        for element in self.items.values() {
            element.resolve_references(resolver);
        }
    }
}

/// A collection joins item by item, so it repeats nothing itself (0092).
impl<Item: Declared> Repeats for List<Item> {
    fn find_repeated<'a>(&'a self, _earlier: &Self, _found: &mut Vec<&'a Place>) {}
}
