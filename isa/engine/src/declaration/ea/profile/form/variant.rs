use bedrock_declaration::declaration;
use bedrock_declaration::value::bit_string::BitString;
use bedrock_declaration::value::integer::Integer;

#[declaration]
pub struct Variant {
    #[yaml(key = "encoding")]
    encoding: BitString,
    #[yaml(key = "descriptor_bytes")]
    descriptor_bytes: Option<Integer>,
}
