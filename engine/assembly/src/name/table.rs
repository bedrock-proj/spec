//! A table's names: its entries' `encoding` keys, fields of the table, in its declarations and in
//! each addition a later module writes to it, seen from the module that writes them (0090).

pub mod any_table_names;
pub mod table_names;

use bedrock_declaration::failure::failures::Failures;

use crate::failure::Failure;
use crate::name::resolve_names::ResolveNames;
use crate::name::table::table_names::TableNames;
use crate::name::{resolve_added, resolve_kept};
use crate::node::node::Node;
use crate::node::table::Table;
use crate::tree::assembled::Assembled;

impl<'d> ResolveNames<'d> for Table<'d> {
    fn resolve_names(&self, assembled: &Assembled<'d>, failures: &mut Failures<Failure>) {
        resolve_kept(self, assembled, failures, |declaration, names| {
            declaration.resolve_table_names(names);
        });
        resolve_added(
            self.path(),
            self.additions(),
            assembled,
            failures,
            TableNames::resolve_table_names,
        );
    }
}
