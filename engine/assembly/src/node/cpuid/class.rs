pub mod leaf;

use bedrock_isa::declaration::cpuid::class::Class as ClassDeclaration;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// A CPUID class (`isa/cpuid/BASE`).
pub struct Class<'d> {
    declarations: Declarations<'d, ClassDeclaration>,
    path: NodePath,
}

impl<'d> Class<'d> {
    #[must_use]
    pub fn of(declaration: &'d ClassDeclaration, path: NodePath, module: Module) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d ClassDeclaration {
        self.declarations.first()
    }
}

keeps!(Class, ClassDeclaration);
