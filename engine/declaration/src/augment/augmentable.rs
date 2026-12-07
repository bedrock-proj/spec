use std::fmt::Debug;

use derive_visitor::Drive;

use crate::augment::nothing::Nothing;

/// What a fragment of this type adds (0071). A value adds nothing.
pub trait Augmentable {
    type Addition: Debug + Drive + 'static;
}

impl Augmentable for () {
    type Addition = Nothing;
}

impl<Item: Augmentable> Augmentable for Option<Item> {
    type Addition = Item::Addition;
}

/// A boxed type adds its addition boxed, so a type that holds itself has an addition of finite size.
impl<Item: Augmentable> Augmentable for Box<Item> {
    type Addition = Box<Item::Addition>;
}
