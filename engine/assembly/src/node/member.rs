use derive_getters::Getters;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::Keeps;
use crate::tree::node_path::NodePath;

/// A part of a node that is not a node: each module's declaration of it, and the node that holds
/// it. Its module is the first that declares it, which may be an extension that adds it to a base
/// node (0048, 0092).
#[derive(Debug, Getters)]
pub struct Member<'d, Target: ?Sized> {
    #[getter(skip)]
    declarations: Declarations<'d, Target>,
    holder: NodePath,
}

impl<'d, Target: ?Sized> Member<'d, Target> {
    #[must_use]
    pub fn of(declaration: &'d Target, holder: NodePath, module: Module) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            holder,
        }
    }

    /// The declaration of the module that declares it first.
    #[must_use]
    pub fn declaration(&self) -> &'d Target {
        self.declarations.first()
    }

    /// The module that declares it first.
    #[must_use]
    pub fn module(&self) -> Module {
        self.declarations.module()
    }
}

impl<'d, Target: ?Sized> Keeps<'d> for Member<'d, Target> {
    type Declaration = Target;

    fn declarations(&self) -> &Declarations<'d, Target> {
        &self.declarations
    }

    fn declarations_mut(&mut self) -> &mut Declarations<'d, Target> {
        &mut self.declarations
    }
}
