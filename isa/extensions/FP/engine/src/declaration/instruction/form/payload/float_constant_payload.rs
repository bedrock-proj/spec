pub mod float_constant;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;
use bedrock_isa::declaration::instruction::operand::Operand;

use crate::declaration::instruction::form::payload::float_constant_payload::float_constant::FloatConstant;

#[declaration]
pub struct FloatConstantPayload {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "bytes")]
    bytes: Integer,
    #[yaml(key = "values")]
    values: ListCollection<FloatConstant>,
}
