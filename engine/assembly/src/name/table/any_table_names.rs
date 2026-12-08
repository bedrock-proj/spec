use bedrock_declaration::table::any_table::AnyTable;

use crate::name::table::table_names::TableNames;

/// A table of any item type, as its node keeps it: a table whose names it resolves as a part of
/// itself (0090).
pub trait AnyTableNames<'d>: AnyTable + TableNames<'d> {}

impl<'d, Table: AnyTable + TableNames<'d>> AnyTableNames<'d> for Table {}
