use bedrock_isa::declaration::module::Module as ModuleDeclaration;

use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// The root of a module's tree (`isa`).
pub struct Module<'d> {
    declarations: Declarations<'d, ModuleDeclaration>,
    path: NodePath,
}

impl<'d> Module<'d> {
    #[must_use]
    pub fn of(
        declaration: &'d ModuleDeclaration,
        path: NodePath,
        module: crate::module::Module,
    ) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d ModuleDeclaration {
        self.declarations.first()
    }
}

keeps!(Module, ModuleDeclaration);
