pub mod range;

use derive_visitor::Drive;
use saphyr::{MarkedYamlOwned, YamlDataOwned};

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::nothing::Nothing;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::reading::context::Context;
use crate::reading::fields::Fields;
use crate::reading::from_yaml::FromYaml;
use crate::reference::Reference;
use crate::set::range::Range;

/// One item, a range, or a list of sets (0075).
#[derive(Debug, Drive)]
pub enum Set<Item: Declared> {
    Item(Item),
    Range(Range<Item>),
    List(Vec<Set<Item>>),
}

impl<Item: Declared + FromYaml> FromYaml for Set<Item>
where
    Range<Item>: FromYaml,
{
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        match &yaml.data {
            YamlDataOwned::Sequence(sequence) => {
                let mut failures = Failures::default();
                let sets: Vec<_> = sequence
                    .iter()
                    .filter_map(|set| failures.keep(Self::read_yaml(set, context)))
                    .collect();
                failures.into_result().map(|()| Self::List(sets))
            }
            YamlDataOwned::Mapping(_) => {
                let mut fields = Fields::new(yaml, context)?;
                if let Some(collection) = fields.take("collection") {
                    let set = Self::read_collection(collection, &mut fields, context);
                    fields.finish_with(set, context)
                } else {
                    Range::read_yaml(yaml, context).map(Self::Range)
                }
            }
            _ => Item::read_yaml(yaml, context).map(Self::Item),
        }
    }
}

impl<Item: Declared + FromYaml> Set<Item>
where
    Range<Item>: FromYaml,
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

impl<Item: Declared> Augmentable for Set<Item> {
    type Addition = Nothing;
}
