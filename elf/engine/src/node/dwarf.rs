use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::dwarf::Dwarf as DwarfDeclaration;
use bedrock_assembly::abi::child::child;

/// The DWARF register numbers (`elf/dwarf`).
#[derive(Getters)]
pub struct Dwarf<'d> {
    declaration: &'d DwarfDeclaration,
    path: NodePath,
}

impl<'d> Dwarf<'d> {
    #[must_use]
    pub fn of(declaration: &'d DwarfDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Dwarf);
