use crate::declaration::instruction::operand::Operand;
use bedrock_declaration::declaration;

#[declaration]
pub struct RegisterPairField {
    #[yaml(key = "operand")]
    operand: Operand,
}
