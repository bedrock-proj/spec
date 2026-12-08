use std::fmt::Debug;

use crate::augment::nothing::Nothing;

/// What an addition to this type adds (0071). A value adds nothing.
pub trait Augmentable {
    type Addition: Debug + 'static;

    /// What a record's addition holds for a field of this type: its addition, optional, or, for a
    /// name, the name, required, which the addition joins by (0071).
    type AdditionField: Debug + 'static;
}

impl Augmentable for () {
    type Addition = Nothing;
    type AdditionField = Option<Nothing>;
}

/// An optional field holds its type's addition, optional. An optional name is no key: its
/// addition is `Nothing`, so an addition that writes it fails.
impl<Item: Augmentable> Augmentable for Option<Item> {
    type Addition = Item::Addition;
    type AdditionField = Option<Item::Addition>;
}

/// A boxed type adds its addition boxed, so a type that holds itself has an addition of finite size.
impl<Item: Augmentable> Augmentable for Box<Item> {
    type Addition = Box<Item::Addition>;
    type AdditionField = Option<Box<Item::Addition>>;
}
