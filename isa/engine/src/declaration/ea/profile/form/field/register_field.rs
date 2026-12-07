use crate::declaration::register::group::Group;
use bedrock_declaration::declaration;
use bedrock_declaration::value::name::Name;

#[declaration]
pub struct RegisterField {
    #[yaml(key = "name")]
    name: Name,
    #[yaml(key = "group")]
    group: Group,
}
