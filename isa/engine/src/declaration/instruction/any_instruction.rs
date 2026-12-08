use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::reading::located::Located;

use crate::declaration::instruction::Instruction;

/// An instruction of any module. A place that takes an instruction of any module holds
/// `Reference<dyn AnyInstruction>`.
pub trait AnyInstruction: Located {}

impl<Payload: Declared, Keys: Declared> AnyInstruction for Instruction<Payload, Keys> {}
