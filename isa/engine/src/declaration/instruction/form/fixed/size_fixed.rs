use crate::declaration::instruction::operand::Operand;
use crate::declaration::size::any_size::AnySize;
use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;

#[declaration]
pub struct SizeFixed {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "size")]
    size: Reference<dyn AnySize>,
}
