use bedrock_declaration::augment::declared::Declared;

use crate::declaration::instruction::Instruction;

/// An instruction of any module. A place that takes an instruction of any module holds
/// `Reference<dyn AnyInstruction>`.
pub trait AnyInstruction {}

impl<Payload: Declared, Keys: Declared> AnyInstruction for Instruction<Payload, Keys> {}
