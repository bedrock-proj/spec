use derive_getters::Getters;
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
use crate::failure::failures::Failures;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;
use crate::reading::located::Located;
use crate::reference::references::References;
use crate::value::name::Name;

/// A mapping whose keys name its items.
#[derive(Debug, Getters)]
pub struct Map<Item: Declared> {
    /// Each item, or addition, under the name its key gives.
    items: Vec<(Name, Element<Item>)>,
    /// The mapping it was read from (0091).
    place: Place,
}

impl<Item: Declared> Collection for Map<Item> {
    type Item = Item;
}

impl<Item: Declared> Augmentable for Map<Item> {
    type Addition = Self;
    type AdditionField = Option<Self::Addition>;
}

impl<'d, Builder, Item> Children<'d, Builder> for Map<Item>
where
    Item: Declared,
    Element<Item>: Children<'d, Builder>,
{
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        for (_, item) in &self.items {
            item.build_children(builder, at);
        }
    }
}

/// Each item is handed to the builder as a member named by its key; an addition is told to the
/// builder at that member path, and what it adds is walked there (0048, 0092).
impl<'d, Builder, Item> Members<'d, Builder> for Map<Item>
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

impl<Item: Declared + FromYaml> FromYaml for Map<Item>
where
    Item::Addition: FromFields,
{
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let mut failures = Failures::default();
        let mut items = Vec::new();
        for (key, value) in context.mapping(yaml)? {
            let name = failures.keep(Name::read_yaml(key, context));
            let item = failures.keep(Element::read_yaml(value, context));
            if let (Some(name), Some(item)) = (name, item) {
                items.push((name, item));
            }
        }
        failures.into_result().map(|()| Self {
            items,
            place: context.place(yaml),
        })
    }
}

impl<Item: Declared> Located for Map<Item> {
    fn place(&self) -> &Place {
        &self.place
    }
}

impl<Resolver, Item> References<Resolver> for Map<Item>
where
    Item: Declared,
    Element<Item>: References<Resolver>,
{
    fn resolve_references(&self, resolver: &mut Resolver) {
        for (_, item) in &self.items {
            item.resolve_references(resolver);
        }
    }
}

/// A collection joins item by item, so it repeats nothing itself (0092).
impl<Item: Declared> Repeats for Map<Item> {
    fn find_repeated<'a>(&'a self, _earlier: &Self, _found: &mut Vec<&'a Place>) {}
}
