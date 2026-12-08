use std::fmt::Debug;

use crate::augment::augmentable::Augmentable;

/// Every declaration type. `#[declaration]` bounds each type parameter by it; how a type is read is
/// bounded where it is read.
pub trait Declared: Augmentable + Debug + 'static {}

impl<T: Augmentable + Debug + 'static> Declared for T {}
