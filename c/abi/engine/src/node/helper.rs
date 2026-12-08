use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::helper::Helper as HelperDeclaration;
use bedrock_assembly::abi::child::child;

/// A helper function (`c/abi/helpers/__multi3`).
#[derive(Getters)]
pub struct Helper<'d> {
    declaration: &'d HelperDeclaration,
    path: NodePath,
}

impl<'d> Helper<'d> {
    #[must_use]
    pub fn of(declaration: &'d HelperDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Helper);
