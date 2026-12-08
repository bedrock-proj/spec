use bedrock_isa::declaration::control_registers::ControlRegisters as ControlRegistersDeclaration;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// The list of control registers (`isa/control_registers`): its registers are its children, and
/// their encodings' keys name its `fields`, as a group's registers name the group's (0043).
pub struct ControlRegisters<'d> {
    declarations: Declarations<'d, ControlRegistersDeclaration>,
    path: NodePath,
}

impl<'d> ControlRegisters<'d> {
    #[must_use]
    pub fn of(
        declaration: &'d ControlRegistersDeclaration,
        path: NodePath,
        module: Module,
    ) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d ControlRegistersDeclaration {
        self.declarations.first()
    }
}

keeps!(ControlRegisters, ControlRegistersDeclaration);
