use crate::declaration::instruction::operand::Operand;
use crate::declaration::size::Size;
use bedrock_declaration::declaration;

#[declaration]
pub struct SizeFixed {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "size")]
    size: Size,
}
