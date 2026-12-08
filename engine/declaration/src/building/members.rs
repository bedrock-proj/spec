use crate::building::segments::Segments;

/// A walk through a collection whose items are members of the node it is in (0043): each item is
/// handed to the builder at its member path, `<holder>#<name>`, and puts itself in the tree
/// (0048). `#[declaration]` calls it for a field marked `#[members]`; a collection walked any
/// other way makes no members.
pub trait Members<'d, Builder> {
    fn build_members(&'d self, builder: &mut Builder, at: &Segments<'d>);
}

impl<'d, Builder, Item: Members<'d, Builder>> Members<'d, Builder> for Option<Item> {
    fn build_members(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        if let Some(item) = self {
            item.build_members(builder, at);
        }
    }
}
