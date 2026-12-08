use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::code_model::CodeModel as CodeModelDeclaration;
use bedrock_assembly::abi::child::child;

/// A code model (`elf/code_models/small`).
#[derive(Getters)]
pub struct CodeModel<'d> {
    declaration: &'d CodeModelDeclaration,
    path: NodePath,
}

impl<'d> CodeModel<'d> {
    #[must_use]
    pub fn of(declaration: &'d CodeModelDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(CodeModel);
