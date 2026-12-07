use bedrock_declaration::declaration;
use bedrock_declaration::value::boolean::Boolean;
use bedrock_declaration::value::integer::Integer;

use crate::declaration::instruction::operand::Operand;
use crate::declaration::register::Register;

#[declaration]
pub struct DisplacementPayload {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "bytes")]
    bytes: Option<Integer>,
    #[yaml(key = "signed")]
    signed: Boolean,
    #[yaml(key = "base")]
    base: Option<Register>,
}
