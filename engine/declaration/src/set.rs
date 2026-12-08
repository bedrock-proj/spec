pub mod range;
pub mod range_end;

use saphyr::{MarkedYamlOwned, YamlDataOwned};

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::nothing::Nothing;
use crate::augment::repeats::Repeats;
use crate::building::children::Children;
use crate::building::segments::Segments;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::fields::Fields;
use crate::reading::from_yaml::FromYaml;
use crate::reading::located::Located;
use crate::reference::Reference;
use crate::reference::references::References;
use crate::set::range::RangeLiteral;
use crate::set::range_end::RangeEnd;

/// One item, a range, or a list of sets (0075). A list holds the sequence it was read from (0091).
#[derive(Debug)]
pub enum Set<Item: Declared> {
    Item(Item),
    Range(RangeLiteral<Item>),
    List(Vec<Set<Item>>, Place),
}

impl<Item: Declared + FromYaml> FromYaml for Set<Item>
where
    RangeLiteral<Item>: FromYaml,
{
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        match &yaml.data {
            YamlDataOwned::Sequence(sequence) => {
                let mut failures = Failures::default();
                let sets: Vec<_> = sequence
                    .iter()
                    .filter_map(|set| failures.keep(Self::read_yaml(set, context)))
                    .collect();
                failures
                    .into_result()
                    .map(|()| Self::List(sets, context.place(yaml)))
            }
            YamlDataOwned::Mapping(_) => {
                let mut fields = Fields::new(yaml, context)?;
                if let Some(collection) = fields.take("collection") {
                    let set = Self::read_collection(collection, &mut fields, context);
                    fields.finish_with(set, context)
                } else {
                    RangeLiteral::read_yaml(yaml, context).map(Self::Range)
                }
            }
            _ => Item::read_yaml(yaml, context).map(Self::Item),
        }
    }
}

impl<Item: Declared + FromYaml> Set<Item>
where
    RangeLiteral<Item>: FromYaml,
{
    /// `{collection, range}` or `{collection, list}`: the names under it are looked up in `collection`.
    fn read_collection(
        collection: &MarkedYamlOwned,
        fields: &mut Fields<'_>,
        context: &mut Context,
    ) -> Result<Self, Failures> {
        let base = Reference::<Nothing>::read_tagged(collection, context)
            .unwrap_or_else(|| {
                let (text, _) = context.untagged_scalar(collection)?;
                Err(Failure::at(collection, context, Kind::Path(text.to_owned())).into())
            })?
            .path()
            .clone();
        let ((Some(set), None) | (None, Some(set))) = (fields.take("range"), fields.take("list"))
        else {
            return Err(Failure::at(fields.record(), context, Kind::SetCollection).into());
        };
        let outer = context.replace_base(Some(base));
        let read = Self::read_yaml(set, context);
        context.replace_base(outer);
        read
    }
}

impl<Item: Declared + Located> Located for Set<Item> {
    fn place(&self) -> &Place {
        match self {
            Self::Item(item) => item.place(),
            Self::Range(range) => range.place(),
            Self::List(_, place) => place,
        }
    }
}

impl<Item: Declared> Augmentable for Set<Item> {
    type Addition = Nothing;
    type AdditionField = Option<Self::Addition>;
}

impl<'d, Builder, Item> Children<'d, Builder> for Set<Item>
where
    Item: Declared + Children<'d, Builder>,
    RangeLiteral<Item>: Children<'d, Builder>,
{
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        match self {
            Self::Item(item) => item.build_children(builder, at),
            Self::Range(range) => range.build_children(builder, at),
            Self::List(sets, _) => {
                for set in sets {
                    set.build_children(builder, at);
                }
            }
        }
    }
}

/// A range's two ends are walked, and then a range with an end is handed to the resolver (D24).
impl<Resolver, Item> References<Resolver> for Set<Item>
where
    Item: Declared + References<Resolver> + RangeEnd<Resolver>,
    RangeLiteral<Item>: References<Resolver> + Located,
{
    fn resolve_references(&self, resolver: &mut Resolver) {
        match self {
            Self::Item(item) => item.resolve_references(resolver),
            Self::Range(range) => {
                range.resolve_references(resolver);
                if let Some(end) = range.end() {
                    Item::fill_range(range.start(), end, range.place(), resolver);
                }
            }
            Self::List(sets, _) => {
                for set in sets {
                    set.resolve_references(resolver);
                }
            }
        }
    }
}

/// A value: written twice when both write it.
impl<Item: Declared + Located> Repeats for Set<Item> {
    fn find_repeated<'a>(&'a self, _earlier: &Self, found: &mut Vec<&'a Place>) {
        crate::augment::repeats::find_value(self, found);
    }
}
