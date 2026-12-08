use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::plt::Plt as PltDeclaration;
use bedrock_assembly::abi::child::child;

/// The procedure linkage table (`elf/plt`).
#[derive(Getters)]
pub struct Plt<'d> {
    declaration: &'d PltDeclaration,
    path: NodePath,
}

impl<'d> Plt<'d> {
    #[must_use]
    pub fn of(declaration: &'d PltDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Plt);
