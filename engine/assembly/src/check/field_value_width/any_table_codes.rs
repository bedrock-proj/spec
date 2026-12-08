use crate::check::field_value_width::table_codes::TableCodes;
use crate::name::table::any_table_names::AnyTableNames;

/// A table of any item type, as its node keeps it: a table whose names it resolves (0090) and
/// whose codes it checks (0079), as a part of itself.
pub trait AnyTableCodes<'d>: AnyTableNames<'d> + TableCodes<'d> {}

impl<'d, Table: AnyTableNames<'d> + TableCodes<'d>> AnyTableCodes<'d> for Table {}
