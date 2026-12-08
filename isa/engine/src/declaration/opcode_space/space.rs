use bedrock_declaration::declaration;
use bedrock_declaration::set::Set;
use bedrock_declaration::value::boolean::Boolean;
use bedrock_declaration::value::integer::Integer;

#[declaration(referable)]
pub struct Space {
    #[yaml(key = "classes")]
    classes: Option<Set<Integer>>,
    #[yaml(key = "bytes")]
    bytes: Integer,
    #[yaml(key = "custom")]
    custom: Option<Boolean>,
}
