use bedrock_isa::declaration::register::group::{Group as GroupDeclaration, GroupAddition};

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// A register group (`isa/registers/GENERAL`).
pub struct Group<'d> {
    declarations: Declarations<'d, GroupDeclaration>,
    path: NodePath,
    /// Each addition a later module writes to it, with its module, in module order (0048, 0092).
    additions: Vec<(&'d GroupAddition, Module)>,
}

impl<'d> Group<'d> {
    #[must_use]
    pub fn of(declaration: &'d GroupDeclaration, path: NodePath, module: Module) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
            additions: Vec::new(),
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d GroupDeclaration {
        self.declarations.first()
    }

    /// Each addition a later module writes to it, with its module, in module order.
    #[must_use]
    pub fn additions(&self) -> &[(&'d GroupAddition, Module)] {
        &self.additions
    }

    /// Keeps an addition `module` writes to it, after those kept.
    pub fn join(&mut self, addition: &'d GroupAddition, module: Module) {
        self.additions.push((addition, module));
    }
}

keeps!(Group, GroupDeclaration);
