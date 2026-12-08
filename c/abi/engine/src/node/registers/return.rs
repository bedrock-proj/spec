use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::registers::r#return::Return as ReturnDeclaration;
use bedrock_assembly::abi::child::child;

/// The registers a value is returned in (`c/abi/registers/return`).
#[derive(Getters)]
pub struct Return<'d> {
    declaration: &'d ReturnDeclaration,
    path: NodePath,
}

impl<'d> Return<'d> {
    #[must_use]
    pub fn of(declaration: &'d ReturnDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Return);
