use crate::declaration::instruction::operand::Operand;
use crate::declaration::instruction::operand::width::Width;
use crate::declaration::register::group::Group;
use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;

#[declaration]
pub struct RegisterField {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "group")]
    group: Option<Group>,
    #[yaml(key = "width")]
    width: Option<Reference<dyn Width>>,
}
