use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::tlsdesc::Tlsdesc as TlsdescDeclaration;
use bedrock_assembly::abi::child::child;

/// The TLS descriptors (`elf/tlsdesc`).
#[derive(Getters)]
pub struct Tlsdesc<'d> {
    declaration: &'d TlsdescDeclaration,
    path: NodePath,
}

impl<'d> Tlsdesc<'d> {
    #[must_use]
    pub fn of(declaration: &'d TlsdescDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Tlsdesc);
