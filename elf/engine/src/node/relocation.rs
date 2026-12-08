use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::relocation::Relocation as RelocationDeclaration;
use bedrock_assembly::abi::child::child;

/// A relocation (`elf/relocations/R_BEDROCK_ABS32S`).
#[derive(Getters)]
pub struct Relocation<'d> {
    declaration: &'d RelocationDeclaration,
    path: NodePath,
}

impl<'d> Relocation<'d> {
    #[must_use]
    pub fn of(declaration: &'d RelocationDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Relocation);
