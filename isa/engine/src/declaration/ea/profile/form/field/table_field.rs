use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;
use bedrock_declaration::table::any_field::AnyField;
use bedrock_declaration::table::entry::Entry;
use bedrock_declaration::value::name::Name;

#[declaration]
pub struct TableField {
    #[yaml(key = "name")]
    name: Name,
    #[yaml(key = "role")]
    role: Role,
    #[yaml(key = "table")]
    table: Reference<dyn AnyField>,
    #[yaml(key = "allowed", base = table)]
    allowed: Option<Set<Reference<dyn Entry>>>,
}

#[declaration]
pub enum Role {
    #[yaml(word = "size")]
    Size,
}
