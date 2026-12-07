use bedrock_declaration::declaration;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::set::Set;

use crate::declaration::instruction::operand::Operand;

#[declaration]
pub enum Read {
    Fields(Set<LayoutField>),
    #[yaml(key = "condition")]
    Condition(Condition),
}

#[declaration]
pub struct Condition {
    #[yaml(key = "condition")]
    condition: Operand,
}
