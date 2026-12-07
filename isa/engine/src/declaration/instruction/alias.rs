use crate::declaration::instruction::operand::Operand;
use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::table::entry::Entry;

#[declaration]
pub struct Alias {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "value")]
    value: Reference<dyn Entry>,
}
