use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::call_relocation::CallRelocation as CallRelocationDeclaration;
use bedrock_assembly::abi::child::child;

/// The relocations of a call (`c/abi/call_relocation`).
#[derive(Getters)]
pub struct CallRelocation<'d> {
    declaration: &'d CallRelocationDeclaration,
    path: NodePath,
}

impl<'d> CallRelocation<'d> {
    #[must_use]
    pub fn of(declaration: &'d CallRelocationDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(CallRelocation);
