use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::tcb::Tcb as TcbDeclaration;
use bedrock_assembly::abi::child::child;

/// The thread control block (`elf/tcb`).
#[derive(Getters)]
pub struct Tcb<'d> {
    declaration: &'d TcbDeclaration,
    path: NodePath,
}

impl<'d> Tcb<'d> {
    #[must_use]
    pub fn of(declaration: &'d TcbDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Tcb);
