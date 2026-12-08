use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::header::Header as HeaderDeclaration;
use bedrock_assembly::abi::child::child;

/// The ELF header (`elf/header`).
#[derive(Getters)]
pub struct Header<'d> {
    declaration: &'d HeaderDeclaration,
    path: NodePath,
}

impl<'d> Header<'d> {
    #[must_use]
    pub fn of(declaration: &'d HeaderDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Header);
