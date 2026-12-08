//! The page table's names: its formats' `root_level`s, fields of its linear address, in its
//! declarations and in each addition a later module writes to it, seen from the module that
//! writes them (0090).

use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reference::references::References;

use crate::failure::Failure;
use crate::name::resolve_names::ResolveNames;
use crate::name::{resolve_added, resolve_kept};
use crate::node::memory::page_table::PageTable;
use crate::node::node::Node;
use crate::tree::assembled::Assembled;

impl<'d> ResolveNames<'d> for PageTable<'d> {
    fn resolve_names(&self, assembled: &Assembled<'d>, failures: &mut Failures<Failure>) {
        resolve_kept(self, assembled, failures, |declaration, names| {
            declaration.resolve_references(names);
        });
        resolve_added(
            self.path(),
            self.additions(),
            assembled,
            failures,
            |addition, names| addition.resolve_references(names),
        );
    }
}
