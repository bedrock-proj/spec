use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;

use crate::declaration::instruction::operand::Operand;

#[declaration]
pub struct ControlRegisterPayload {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "bytes")]
    bytes: Integer,
}
