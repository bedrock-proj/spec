use crate::augment::declared::Declared;
use crate::reading::located::Located;
use crate::table::field::Field;

/// A field of any table. A place that takes a field of any table holds `Reference<dyn AnyField>`.
pub trait AnyField: Located {}

impl<Item: Declared> AnyField for Field<Item> {}
