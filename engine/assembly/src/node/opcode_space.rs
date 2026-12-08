use bedrock_isa::declaration::opcode_space::OpcodeSpace as OpcodeSpaceDeclaration;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// The opcode spaces (`isa/opcode_space`).
pub struct OpcodeSpace<'d> {
    declarations: Declarations<'d, OpcodeSpaceDeclaration>,
    path: NodePath,
}

impl<'d> OpcodeSpace<'d> {
    #[must_use]
    pub fn of(declaration: &'d OpcodeSpaceDeclaration, path: NodePath, module: Module) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d OpcodeSpaceDeclaration {
        self.declarations.first()
    }
}

keeps!(OpcodeSpace, OpcodeSpaceDeclaration);
