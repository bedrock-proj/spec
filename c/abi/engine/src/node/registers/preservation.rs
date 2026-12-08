use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::registers::preservation::Preservation as PreservationDeclaration;
use bedrock_assembly::abi::child::child;

/// The registers a call preserves and those it does not (`c/abi/registers/preservation`).
#[derive(Getters)]
pub struct Preservation<'d> {
    declaration: &'d PreservationDeclaration,
    path: NodePath,
}

impl<'d> Preservation<'d> {
    #[must_use]
    pub fn of(declaration: &'d PreservationDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Preservation);
