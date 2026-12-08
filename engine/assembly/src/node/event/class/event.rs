use bedrock_isa::declaration::event::class::event::Event as EventDeclaration;
use derive_getters::Getters;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// An event (`isa/event/FAULT/PAGE`).
#[derive(Getters)]
pub struct Event<'d> {
    #[getter(skip)]
    declarations: Declarations<'d, EventDeclaration>,
    #[getter(skip)]
    path: NodePath,
    /// The node it is a child of: its class (`isa/event/FAULT`), whose list of events names the
    /// field its `selector` goes into (0085).
    parent: NodePath,
}

impl<'d> Event<'d> {
    #[must_use]
    pub fn of(
        declaration: &'d EventDeclaration,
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
    pub fn declaration(&self) -> &'d EventDeclaration {
        self.declarations.first()
    }
}

keeps!(Event, EventDeclaration);
