use bedrock_cfi::declaration::landing::Landing as LandingDeclaration;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// The landing instructions of CFI (`isa/landing`).
pub struct Landing<'d> {
    declarations: Declarations<'d, LandingDeclaration>,
    path: NodePath,
}

impl<'d> Landing<'d> {
    #[must_use]
    pub fn of(declaration: &'d LandingDeclaration, path: NodePath, module: Module) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d LandingDeclaration {
        self.declarations.first()
    }
}

keeps!(Landing, LandingDeclaration);
