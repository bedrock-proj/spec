use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::reference::references::References;
use bedrock_declaration::table::{Table as TableDeclaration, TableAddition};

use crate::name::names::Names;

/// A part of a table, as its node keeps it: the declaration of a module that declares it, or an
/// addition a later module writes to it (0071, 0092). The names it holds, its entries' `encoding`
/// keys, are fields of the table (0090).
pub trait TableNames<'d> {
    /// Hands each name the part holds to `names`, whose holder is the table's node.
    fn resolve_table_names(&self, names: &mut Names<'_, 'd>);
}

impl<'d, Item> TableNames<'d> for TableDeclaration<Item>
where
    Item: Declared,
    Self: for<'a> References<Names<'a, 'd>>,
{
    fn resolve_table_names(&self, names: &mut Names<'_, 'd>) {
        self.resolve_references(names);
    }
}

impl<'d, Item> TableNames<'d> for TableAddition<Item>
where
    Item: Declared,
    Self: for<'a> References<Names<'a, 'd>>,
{
    fn resolve_table_names(&self, names: &mut Names<'_, 'd>) {
        self.resolve_references(names);
    }
}
