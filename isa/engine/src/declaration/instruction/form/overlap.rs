use bedrock_declaration::declaration;
use bedrock_declaration::set::Set;

use crate::declaration::instruction::operand::Operand;

#[declaration]
pub struct Overlap {
    #[yaml(key = "operands")]
    operands: Set<Operand>,
}
