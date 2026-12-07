use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;

#[declaration]
pub struct Stack {
    #[yaml(key = "alignment")]
    alignment: Integer,
    #[yaml(key = "argument_slot")]
    argument_slot: Integer,
    #[yaml(key = "first_argument")]
    first_argument: Integer,
    #[yaml(key = "red_zone")]
    red_zone: Integer,
}
