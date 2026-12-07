use crate::declaration::instruction::operand::Operand;
use bedrock_declaration::declaration;

#[declaration]
pub struct ControlRegisterField {
    #[yaml(key = "operand")]
    operand: Operand,
}
