use std::fmt::Debug;

use derive_visitor::Drive;

use crate::augment::augmentable::Augmentable;

/// Every declaration type. `#[declaration]` bounds each type parameter by it; how a type is read is
/// bounded where it is read.
pub trait Declared: Augmentable + Drive + Debug + 'static {}

impl<T: Augmentable + Drive + Debug + 'static> Declared for T {}
