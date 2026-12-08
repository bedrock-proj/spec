use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::properties::Properties as PropertiesDeclaration;
use bedrock_assembly::abi::child::child;

/// The program properties (`elf/properties`); each property, and each bit of one, is its member.
#[derive(Getters)]
pub struct Properties<'d> {
    declaration: &'d PropertiesDeclaration,
    path: NodePath,
}

impl<'d> Properties<'d> {
    #[must_use]
    pub fn of(declaration: &'d PropertiesDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Properties);
