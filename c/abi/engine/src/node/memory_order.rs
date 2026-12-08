use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::memory_order::MemoryOrder as MemoryOrderDeclaration;
use bedrock_assembly::abi::child::child;

/// The C memory orders and their instruction sequences (`c/abi/memory_order`).
#[derive(Getters)]
pub struct MemoryOrder<'d> {
    declaration: &'d MemoryOrderDeclaration,
    path: NodePath,
}

impl<'d> MemoryOrder<'d> {
    #[must_use]
    pub fn of(declaration: &'d MemoryOrderDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(MemoryOrder);
