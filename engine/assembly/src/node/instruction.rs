use crate::name::instruction::any_instruction_names::AnyInstructionNames;
use crate::name::instruction::instruction_names::InstructionNames;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// An instruction (`isa/instructions/JMP`), of any module.
pub struct Instruction<'d> {
    declarations: Declarations<'d, dyn AnyInstructionNames<'d>>,
    path: NodePath,
    /// Each addition a later module writes to it, with its module, in module order (0048, 0092).
    additions: Vec<(&'d dyn InstructionNames<'d>, Module)>,
}

impl<'d> Instruction<'d> {
    #[must_use]
    pub fn of(
        declaration: &'d (dyn AnyInstructionNames<'d> + 'static),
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
    pub fn declaration(&self) -> &'d dyn AnyInstructionNames<'d> {
        self.declarations.first()
    }

    /// Each addition a later module writes to it, with its module, in module order.
    #[must_use]
    pub fn additions(&self) -> &[(&'d dyn InstructionNames<'d>, Module)] {
        &self.additions
    }

    /// Keeps an addition `module` writes to it, after those kept.
    pub fn join(&mut self, addition: &'d dyn InstructionNames<'d>, module: Module) {
        self.additions.push((addition, module));
    }
}

keeps!(Instruction, dyn AnyInstructionNames<'d>);
