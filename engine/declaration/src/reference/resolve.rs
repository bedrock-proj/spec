use crate::reference::id::Id;

/// A tree that holds the `Paths` of `Target`s: what an `Id<Target>` finds in it (0089).
pub trait Resolve<Target: ?Sized> {
    type Found;

    fn found(&self, id: Id<Target>) -> &Self::Found;
}
