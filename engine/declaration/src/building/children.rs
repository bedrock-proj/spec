use crate::building::segments::Segments;

/// A walk through a declaration that hands each child to the builder (0088). `#[declaration]`
/// writes it for each declaration type: a child with a path part goes to `Build`, any other field
/// is walked into, and a value walks nothing.
pub trait Children<'d, Builder> {
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>);
}

impl<'d, Builder, Item: Children<'d, Builder>> Children<'d, Builder> for Option<Item> {
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        if let Some(item) = self {
            item.build_children(builder, at);
        }
    }
}

impl<'d, Builder, Item: Children<'d, Builder> + ?Sized> Children<'d, Builder> for Box<Item> {
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        (**self).build_children(builder, at);
    }
}

impl<'d, Builder, Item: Children<'d, Builder>> Children<'d, Builder> for Vec<Item> {
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        for item in self {
            item.build_children(builder, at);
        }
    }
}

/// A value that is nothing, such as the default of a record's extension keys.
impl<'d, Builder> Children<'d, Builder> for () {
    fn build_children(&'d self, _builder: &mut Builder, _at: &Segments<'d>) {}
}
