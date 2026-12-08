use std::fmt::{self, Debug, Formatter};
use std::marker::PhantomData;

/// The index of a `Target` in the tree's `Paths` of `Target`s (0089).
pub struct Id<Target: ?Sized> {
    index: u32,
    target: PhantomData<fn() -> Box<Target>>,
}

impl<Target: ?Sized> Id<Target> {
    #[must_use]
    pub const fn of(index: u32) -> Self {
        Self {
            index,
            target: PhantomData,
        }
    }

    #[must_use]
    pub const fn index(self) -> u32 {
        self.index
    }
}

impl<Target: ?Sized> Clone for Id<Target> {
    fn clone(&self) -> Self {
        *self
    }
}

impl<Target: ?Sized> Copy for Id<Target> {}

impl<Target: ?Sized> PartialEq for Id<Target> {
    fn eq(&self, other: &Self) -> bool {
        self.index == other.index
    }
}

impl<Target: ?Sized> Eq for Id<Target> {}

impl<Target: ?Sized> Debug for Id<Target> {
    fn fmt(&self, formatter: &mut Formatter<'_>) -> fmt::Result {
        formatter.debug_tuple("Id").field(&self.index).finish()
    }
}
