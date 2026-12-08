use crate::module::Module;

/// Each module's declaration at one path, in module order (0092): the declarations of several
/// modules at one path are one declaration, and the node or member keeps each with its module.
/// The first is that of the module that declares the path first, whose module the node has.
#[derive(Debug)]
pub struct Declarations<'d, Declaration: ?Sized> {
    kept: Vec<(&'d Declaration, Module)>,
}

impl<'d, Declaration: ?Sized> Declarations<'d, Declaration> {
    #[must_use]
    pub fn of(declaration: &'d Declaration, module: Module) -> Self {
        Self {
            kept: vec![(declaration, module)],
        }
    }

    /// The declaration of the module that declares the path first.
    #[must_use]
    pub fn first(&self) -> &'d Declaration {
        self.kept[0].0
    }

    /// The module that declares the path first.
    #[must_use]
    pub fn module(&self) -> Module {
        self.kept[0].1
    }

    /// Each declaration with its module, in module order.
    #[must_use]
    pub fn kept(&self) -> &[(&'d Declaration, Module)] {
        &self.kept
    }

    /// Keeps the declarations of `later`, from modules after these.
    pub fn join(&mut self, later: &Self) {
        self.kept.extend_from_slice(&later.kept);
    }
}
