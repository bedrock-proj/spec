use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::augment::element::Element;
use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::table::entry::Entry;
use bedrock_declaration::table::field::Field as TableField;
use bedrock_declaration::table::{Table as TableDeclaration, TableAddition};

use crate::failure::Failure;
use crate::name::table::table_names::TableNames;
use crate::node::member::Member;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;
use crate::tree::target_paths::TargetPaths;

/// A part of a table, as its node keeps it: the names it holds (0090), and the codes its entries'
/// encodings give the table's fields (0079). An entry an addition adds is the table's, so its
/// codes go into the table's fields too.
pub trait TableCodes<'d>: TableNames<'d> {
    /// Fails each code an entry's encoding gives a field of the table that does not fit in the
    /// field's `bits`, at the code.
    fn check_codes(&self, assembled: &Assembled<'d>, failures: &mut Failures<Failure>);
}

impl<'d, Item> TableCodes<'d> for TableDeclaration<Item>
where
    Item: Entry + Declared,
    Self: TableNames<'d>,
    TargetPaths<'d>: Lookup<TableField<Item>, Found = Member<'d, TableField<Item>>>,
{
    fn check_codes(&self, assembled: &Assembled<'d>, failures: &mut Failures<Failure>) {
        check_entries(self.table(), assembled, failures);
    }
}

/// An addition's new entries give codes; an addition to an entry writes no `encoding`, since a
/// map of values adds nothing.
impl<'d, Item> TableCodes<'d> for TableAddition<Item>
where
    Item: Entry + Declared,
    Self: TableNames<'d>,
    TargetPaths<'d>: Lookup<TableField<Item>, Found = Member<'d, TableField<Item>>>,
{
    fn check_codes(&self, assembled: &Assembled<'d>, failures: &mut Failures<Failure>) {
        if let Some(table) = self.table() {
            check_entries(table, assembled, failures);
        }
    }
}

/// Fails each code an entry of `table` gives a field that does not fit in the field's `bits`.
fn check_entries<'d, Item>(
    table: &ListCollection<Item>,
    assembled: &Assembled<'d>,
    failures: &mut Failures<Failure>,
) where
    Item: Entry + Declared,
    TargetPaths<'d>: Lookup<TableField<Item>, Found = Member<'d, TableField<Item>>>,
{
    for (_, element) in table.items() {
        if let Element::Item(entry) = element
            && let Some(codes) = entry.codes()
        {
            assembled.check_encoding(codes, failures);
        }
    }
}
