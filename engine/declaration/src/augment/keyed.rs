use crate::augment::nothing::Nothing;
use crate::value::name::Name;

/// An addition in an ordered list, which has no keys, names the item it adds to by the name it
/// keeps (0071): its key. `#[declaration]` writes it for each record's addition, from the field
/// that keeps a name, and for each union's.
pub trait Keyed {
    /// The name it joins by, if it keeps one.
    fn key(&self) -> Option<&Name>;
}

/// A field an addition holds optional is no key.
impl<Item> Keyed for Option<Item> {
    fn key(&self) -> Option<&Name> {
        None
    }
}

impl<Item: Keyed> Keyed for Box<Item> {
    fn key(&self) -> Option<&Name> {
        (**self).key()
    }
}

impl Keyed for Nothing {
    fn key(&self) -> Option<&Name> {
        match *self {}
    }
}
