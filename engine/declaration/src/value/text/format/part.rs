use crate::augment::declared::Declared;
use crate::building::children::Children;
use crate::building::segments::Segments;
use crate::reference::references::References;

#[derive(Debug)]
pub enum Part<Item: Declared> {
    Text(String),
    Placeholder(Item),
}

impl<'d, Builder, Item> Children<'d, Builder> for Part<Item>
where
    Item: Declared + Children<'d, Builder>,
{
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        match self {
            Self::Text(_) => {}
            Self::Placeholder(item) => item.build_children(builder, at),
        }
    }
}

impl<Resolver, Item> References<Resolver> for Part<Item>
where
    Item: Declared + References<Resolver>,
{
    fn resolve_references(&self, resolver: &mut Resolver) {
        match self {
            Self::Text(_) => {}
            Self::Placeholder(item) => item.resolve_references(resolver),
        }
    }
}
