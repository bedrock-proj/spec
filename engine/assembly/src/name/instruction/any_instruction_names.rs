use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;

use crate::name::instruction::instruction_names::InstructionNames;

/// An instruction of any module, as its node keeps it: an instruction whose names it resolves as
/// a part of itself (0090).
pub trait AnyInstructionNames<'d>: AnyInstruction + InstructionNames<'d> {}

impl<'d, Instruction: AnyInstruction + InstructionNames<'d>> AnyInstructionNames<'d>
    for Instruction
{
}
