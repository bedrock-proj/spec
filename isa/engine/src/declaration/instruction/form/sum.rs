use bedrock_declaration::declaration;
use bedrock_declaration::set::Set;

use crate::declaration::instruction::operand::Operand;

#[declaration]
pub struct Sum {
    #[yaml(key = "operands")]
    operands: Set<Operand>,
    #[yaml(key = "below")]
    below: Operand,
}
