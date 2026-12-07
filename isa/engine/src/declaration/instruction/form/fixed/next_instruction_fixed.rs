use bedrock_declaration::declaration;
use bedrock_declaration::value::boolean::Boolean;

use crate::declaration::instruction::operand::Operand;

#[declaration]
pub struct NextInstructionFixed {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "next_instruction")]
    next_instruction: Boolean,
}
