use crate::name::ea::profile::form::any_form_names::AnyFormNames;
use crate::name::ea::profile::form::form_names::FormNames;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// An EA form (`isa/ea/EA/IMM`), of any module.
pub struct Form<'d> {
    declarations: Declarations<'d, dyn AnyFormNames<'d>>,
    path: NodePath,
    /// Each addition a later module writes to it, with its module, in module order (0071, 0092).
    additions: Vec<(&'d dyn FormNames<'d>, Module)>,
}

impl<'d> Form<'d> {
    #[must_use]
    pub fn of(
        declaration: &'d (dyn AnyFormNames<'d> + 'static),
        path: NodePath,
        module: Module,
    ) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
            additions: Vec::new(),
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d dyn AnyFormNames<'d> {
        self.declarations.first()
    }

    /// Each addition a later module writes to it, with its module, in module order.
    #[must_use]
    pub fn additions(&self) -> &[(&'d dyn FormNames<'d>, Module)] {
        &self.additions
    }

    /// Keeps an addition `module` writes to it, after those kept.
    pub fn join(&mut self, addition: &'d dyn FormNames<'d>, module: Module) {
        self.additions.push((addition, module));
    }
}

keeps!(Form, dyn AnyFormNames<'d>);
