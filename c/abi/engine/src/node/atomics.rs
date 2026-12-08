use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::atomics::Atomics as AtomicsDeclaration;
use bedrock_assembly::abi::child::child;

/// The atomic primitives and read-modify-write operations (`c/abi/atomics`).
#[derive(Getters)]
pub struct Atomics<'d> {
    declaration: &'d AtomicsDeclaration,
    path: NodePath,
}

impl<'d> Atomics<'d> {
    #[must_use]
    pub fn of(declaration: &'d AtomicsDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Atomics);
