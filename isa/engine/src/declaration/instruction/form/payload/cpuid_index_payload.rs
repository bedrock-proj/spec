use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;

use crate::declaration::cpuid::class::leaf::Leaf;
use crate::declaration::instruction::operand::Operand;

#[declaration]
pub struct CpuidIndexPayload {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "bytes")]
    bytes: Integer,
    #[yaml(key = "leaf")]
    leaf: Leaf,
}
