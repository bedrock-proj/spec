use saphyr::MarkedYamlOwned;

use crate::augment::declared::Declared;
use crate::building::adds::Adds;
use crate::building::children::Children;
use crate::building::segments::Segments;
use crate::failure::failures::Failures;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::fields::Fields;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;
use crate::reading::located::Located;
use crate::reference::references::References;

/// A collection item: read as its type when it writes every key the type requires, and as the
/// type's addition otherwise (0071, 0092).
#[derive(Debug)]
pub enum Element<Item: Declared> {
    Item(Item),
    Addition(Item::Addition),
}

impl<Item: Declared + FromYaml> FromYaml for Element<Item>
where
    Item::Addition: FromFields,
{
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        if Item::writes_required(yaml, context) {
            Item::read_yaml(yaml, context).map(Self::Item)
        } else {
            Fields::read_record(yaml, context).map(Self::Addition)
        }
    }
}

/// An element is where its item or its addition is.
impl<Item> Located for Element<Item>
where
    Item: Declared + Located,
    Item::Addition: Located,
{
    fn place(&self) -> &Place {
        match self {
            Self::Item(item) => item.place(),
            Self::Addition(addition) => addition.place(),
        }
    }
}

impl<Item: Declared> Element<Item> {
    /// Tells the builder of an addition at `at`, the path of the item it adds to, and walks what
    /// it adds there (0048, 0092). An item is given back, for its holder to build or walk.
    pub fn walk_addition<'d, Builder>(
        &'d self,
        builder: &mut Builder,
        at: &Segments<'d>,
    ) -> Option<&'d Item>
    where
        Item::Addition: Children<'d, Builder> + Located,
        Builder: Adds<'d>,
    {
        match self {
            Self::Item(item) => Some(item),
            Self::Addition(addition) => {
                builder.add(addition.place(), at);
                addition.build_children(builder, at);
                None
            }
        }
    }
}

/// An item is walked into; an addition is walked where it is.
impl<'d, Builder, Item> Children<'d, Builder> for Element<Item>
where
    Item: Declared + Children<'d, Builder>,
    Item::Addition: Children<'d, Builder> + Located,
    Builder: Adds<'d>,
{
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        if let Some(item) = self.walk_addition(builder, at) {
            item.build_children(builder, at);
        }
    }
}

impl<Resolver, Item> References<Resolver> for Element<Item>
where
    Item: Declared + References<Resolver>,
    Item::Addition: References<Resolver>,
{
    fn resolve_references(&self, resolver: &mut Resolver) {
        match self {
            Self::Item(item) => item.resolve_references(resolver),
            Self::Addition(addition) => addition.resolve_references(resolver),
        }
    }
}
