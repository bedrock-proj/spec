use crate::declaration::instruction::operand::Operand;
use crate::declaration::instruction::operand::width::Width;
use crate::declaration::register::Register;
use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;

#[declaration]
pub struct RegisterFixed {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "register")]
    register: Register,
    #[yaml(key = "width")]
    width: Option<Reference<dyn Width>>,
}
