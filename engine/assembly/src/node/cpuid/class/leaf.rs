pub mod index;

use bedrock_isa::declaration::cpuid::class::leaf::Leaf as LeafDeclaration;
use derive_getters::Getters;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// A CPUID leaf (`isa/cpuid/BASE/INSTRUCTIONS`).
#[derive(Getters)]
pub struct Leaf<'d> {
    #[getter(skip)]
    declarations: Declarations<'d, LeafDeclaration>,
    #[getter(skip)]
    path: NodePath,
    /// The node it is a child of: its class (`isa/cpuid/BASE`), whose list of leaves names the
    /// field its number goes into (0085).
    parent: NodePath,
}

impl<'d> Leaf<'d> {
    #[must_use]
    pub fn of(
        declaration: &'d LeafDeclaration,
        path: NodePath,
        parent: NodePath,
        module: Module,
    ) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
            parent,
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d LeafDeclaration {
        self.declarations.first()
    }
}

keeps!(Leaf, LeafDeclaration);
