use bedrock_isa::declaration::memory::page_table::{
    PageTable as PageTableDeclaration, PageTableAddition,
};

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// The page table (`isa/memory/page_table`).
pub struct PageTable<'d> {
    declarations: Declarations<'d, PageTableDeclaration>,
    path: NodePath,
    /// Each addition a later module writes to it, with its module, in module order (0071, 0092).
    additions: Vec<(&'d PageTableAddition, Module)>,
}

impl<'d> PageTable<'d> {
    #[must_use]
    pub fn of(declaration: &'d PageTableDeclaration, path: NodePath, module: Module) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
            additions: Vec::new(),
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d PageTableDeclaration {
        self.declarations.first()
    }

    /// Each addition a later module writes to it, with its module, in module order.
    #[must_use]
    pub fn additions(&self) -> &[(&'d PageTableAddition, Module)] {
        &self.additions
    }

    /// Keeps an addition `module` writes to it, after those kept.
    pub fn join(&mut self, addition: &'d PageTableAddition, module: Module) {
        self.additions.push((addition, module));
    }
}

keeps!(PageTable, PageTableDeclaration);
