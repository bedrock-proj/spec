use derive_getters::Getters;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::element::Element;
use crate::augment::keyed::Keyed;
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
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;
use crate::reading::located::Located;
use crate::reference::references::References;

#[derive(Debug, Getters)]
pub struct OrderedList<Item: Declared> {
    items: Vec<Element<Item>>,
    /// The sequence it was read from (0091).
    place: Place,
}

impl<Item: Declared> Collection for OrderedList<Item> {
    type Item = Item;
}

impl<Item: Declared> Augmentable for OrderedList<Item> {
    type Addition = Self;
    type AdditionField = Option<Self::Addition>;
}

/// Each item is walked into under the holder; an addition at the path of the item it adds to.
impl<'d, Builder, Item> Children<'d, Builder> for OrderedList<Item>
where
    Item: Declared,
    Item::Addition: Keyed,
    Element<Item>: Children<'d, Builder>,
{
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        for element in &self.items {
            element.build_children(builder, &element_at(element, at));
        }
    }
}

/// Each item is handed to the builder under the holder, and names itself as a member, since an
/// ordered list has no keys. An addition is told to the builder at the member path of the name it
/// keeps, the path of the item it adds to, and what it adds is walked there (0048, 0071, 0092).
impl<'d, Builder, Item> Members<'d, Builder> for OrderedList<Item>
where
    Item: Declared,
    Item::Addition: Children<'d, Builder> + Located + Keyed,
    Builder: Build<'d, Item> + Adds<'d>,
{
    fn build_members(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        for element in &self.items {
            let at = element_at(element, at);
            match element {
                Element::Item(item) => builder.build(item, at),
                Element::Addition(addition) => builder.build_addition(addition, at),
            }
        }
    }
}

/// The path an element of the list at `at` is walked at: the holder's for an item, which names
/// itself, and for an addition the member path of the name it keeps, which reading makes sure of.
fn element_at<'d, Item>(element: &'d Element<Item>, at: &Segments<'d>) -> Segments<'d>
where
    Item: Declared,
    Item::Addition: Keyed,
{
    match element {
        Element::Addition(addition) => {
            let name = addition
                .key()
                .expect("reading keeps only ordered-list additions that keep a name");
            at.member(name.text(), name.place())
        }
        Element::Item(_) => at.clone(),
    }
}

/// An addition must keep the name of the item it adds to, which an ordered list has no key for
/// (0071).
impl<Item: Declared + FromYaml> FromYaml for OrderedList<Item>
where
    Item::Addition: FromFields + Keyed + Located,
{
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let mut failures = Failures::default();
        let mut items = Vec::new();
        for item in context.sequence(yaml)? {
            let Some(element) = failures.keep(Element::<Item>::read_yaml(item, context)) else {
                continue;
            };
            if let Element::Addition(addition) = &element
                && addition.key().is_none()
            {
                failures.push(Failure::new(
                    Kind::UnnamedAddition,
                    Some(addition.place().clone()),
                ));
                continue;
            }
            items.push(element);
        }
        failures.into_result().map(|()| Self {
            items,
            place: context.place(yaml),
        })
    }
}

impl<Item: Declared> Located for OrderedList<Item> {
    fn place(&self) -> &Place {
        &self.place
    }
}

impl<Resolver, Item> References<Resolver> for OrderedList<Item>
where
    Item: Declared,
    Element<Item>: References<Resolver>,
{
    fn resolve_references(&self, resolver: &mut Resolver) {
        self.items.resolve_references(resolver);
    }
}

/// A collection joins item by item, so it repeats nothing itself (0092).
impl<Item: Declared> Repeats for OrderedList<Item> {
    fn find_repeated<'a>(&'a self, _earlier: &Self, _found: &mut Vec<&'a Place>) {}
}
