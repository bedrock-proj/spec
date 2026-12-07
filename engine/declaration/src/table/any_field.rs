use crate::augment::declared::Declared;
use crate::table::field::Field;

/// A field of any table. A place that takes a field of any table holds `Reference<dyn AnyField>`.
pub trait AnyField {}

impl<Item: Declared> AnyField for Field<Item> {}
