use crate::augment::declared::Declared;
use crate::reading::located::Located;
use crate::table::Table;

/// A table of any items. A table's node holds its declaration as `&dyn AnyTable`, so one node
/// kind holds the tables of every item type.
pub trait AnyTable: Located {}

impl<Item: Declared> AnyTable for Table<Item> {}
