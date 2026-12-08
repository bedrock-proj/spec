use bedrock_isa::declaration::cpuid::class::leaf::index::Index as IndexDeclaration;
use derive_getters::Getters;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// A CPUID index (`isa/cpuid/BASE/INSTRUCTIONS/FEATURES`).
#[derive(Getters)]
pub struct Index<'d> {
    #[getter(skip)]
    declarations: Declarations<'d, IndexDeclaration>,
    #[getter(skip)]
    path: NodePath,
    /// The node it is a child of: its leaf (`isa/cpuid/BASE/INSTRUCTIONS`), whose list of
    /// indices names the field its numbers go into (0085).
    parent: NodePath,
}

impl<'d> Index<'d> {
    #[must_use]
    pub fn of(
        declaration: &'d IndexDeclaration,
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
    pub fn declaration(&self) -> &'d IndexDeclaration {
        self.declarations.first()
    }
}

keeps!(Index, IndexDeclaration);
