use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::got::Got as GotDeclaration;
use bedrock_assembly::abi::child::child;

/// The global offset table (`elf/got`).
#[derive(Getters)]
pub struct Got<'d> {
    declaration: &'d GotDeclaration,
    path: NodePath,
}

impl<'d> Got<'d> {
    #[must_use]
    pub fn of(declaration: &'d GotDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Got);
