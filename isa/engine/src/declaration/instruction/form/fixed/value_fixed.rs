use bedrock_declaration::declaration;
use bedrock_declaration::value::field_value::FieldValue;

use crate::declaration::instruction::operand::Operand;

#[declaration]
pub struct ValueFixed {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "value")]
    value: FieldValue,
}
