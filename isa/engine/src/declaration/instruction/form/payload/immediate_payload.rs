use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::value::boolean::Boolean;
use bedrock_declaration::value::integer::Integer;

use crate::declaration::instruction::operand::Operand;
use crate::declaration::instruction::operand::width::Width;

#[declaration]
pub struct ImmediatePayload {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "bytes")]
    bytes: Option<Integer>,
    #[yaml(key = "signed")]
    signed: Boolean,
    #[yaml(key = "width")]
    width: Option<Reference<dyn Width>>,
}
