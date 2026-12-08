use bedrock_isa::declaration::record::{Record as RecordDeclaration, RecordAddition};

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// A record: the event frame (`isa/event/frame`), a stack record or a state record (D31).
pub struct Record<'d> {
    declarations: Declarations<'d, RecordDeclaration>,
    path: NodePath,
    /// Each addition a later module writes to it, with its module, in module order (0048, 0092).
    additions: Vec<(&'d RecordAddition, Module)>,
}

impl<'d> Record<'d> {
    #[must_use]
    pub fn of(declaration: &'d RecordDeclaration, path: NodePath, module: Module) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
            additions: Vec::new(),
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d RecordDeclaration {
        self.declarations.first()
    }

    /// Each addition a later module writes to it, with its module, in module order.
    #[must_use]
    pub fn additions(&self) -> &[(&'d RecordAddition, Module)] {
        &self.additions
    }

    /// Keeps an addition `module` writes to it, after those kept.
    pub fn join(&mut self, addition: &'d RecordAddition, module: Module) {
        self.additions.push((addition, module));
    }
}

keeps!(Record, RecordDeclaration);
