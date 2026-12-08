/// A walk through a declaration that hands each reference to the resolver (0088).
/// `#[declaration]` writes it for each declaration type, through every field.
pub trait References<Resolver> {
    fn resolve_references(&self, resolver: &mut Resolver);
}

impl<Resolver, Item: References<Resolver>> References<Resolver> for Option<Item> {
    fn resolve_references(&self, resolver: &mut Resolver) {
        if let Some(item) = self {
            item.resolve_references(resolver);
        }
    }
}

impl<Resolver, Item: References<Resolver> + ?Sized> References<Resolver> for Box<Item> {
    fn resolve_references(&self, resolver: &mut Resolver) {
        (**self).resolve_references(resolver);
    }
}

impl<Resolver, Item: References<Resolver>> References<Resolver> for Vec<Item> {
    fn resolve_references(&self, resolver: &mut Resolver) {
        for item in self {
            item.resolve_references(resolver);
        }
    }
}

/// A value that is nothing, such as the default of a record's extension keys.
impl<Resolver> References<Resolver> for () {
    fn resolve_references(&self, _resolver: &mut Resolver) {}
}
