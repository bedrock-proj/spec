use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::name::Name;

#[declaration]
pub struct Machine {
    #[yaml(key = "name")]
    name: Name,
    #[yaml(key = "value")]
    value: Integer,
}
