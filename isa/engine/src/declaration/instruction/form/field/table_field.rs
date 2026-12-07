use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;
use bedrock_declaration::table::any_field::AnyField;
use bedrock_declaration::table::entry::Entry;

use crate::declaration::instruction::operand::Operand;

#[declaration]
pub struct TableField {
    #[yaml(key = "operand")]
    operand: Option<Operand>,
    #[yaml(key = "payload")]
    payload: Option<Operand>,
    #[yaml(key = "table")]
    table: Reference<dyn AnyField>,
    #[yaml(key = "allowed", base = table)]
    allowed: Option<Set<Reference<dyn Entry>>>,
    #[yaml(key = "excluded", base = table)]
    excluded: Option<Set<Reference<dyn Entry>>>,
}
