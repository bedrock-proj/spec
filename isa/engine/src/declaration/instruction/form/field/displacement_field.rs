use bedrock_declaration::declaration;
use bedrock_declaration::value::boolean::Boolean;

use crate::declaration::instruction::operand::Operand;
use crate::declaration::register::Register;

#[declaration]
pub struct DisplacementField {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "signed")]
    signed: Boolean,
    #[yaml(key = "base")]
    base: Option<Register>,
}
