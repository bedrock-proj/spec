use bedrock_isa::declaration::trigger::Trigger as TriggerDeclaration;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// The trigger slots (`isa/trigger`).
pub struct Trigger<'d> {
    declarations: Declarations<'d, TriggerDeclaration>,
    path: NodePath,
}

impl<'d> Trigger<'d> {
    #[must_use]
    pub fn of(declaration: &'d TriggerDeclaration, path: NodePath, module: Module) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d TriggerDeclaration {
        self.declarations.first()
    }
}

keeps!(Trigger, TriggerDeclaration);
