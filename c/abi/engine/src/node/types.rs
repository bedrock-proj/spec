use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::types::Types as TypesDeclaration;
use bedrock_assembly::abi::child::child;

/// The C types (`c/abi/types`).
#[derive(Getters)]
pub struct Types<'d> {
    declaration: &'d TypesDeclaration,
    path: NodePath,
}

impl<'d> Types<'d> {
    #[must_use]
    pub fn of(declaration: &'d TypesDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Types);
