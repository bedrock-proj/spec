use bedrock_declaration::declaration;
use bedrock_declaration::value::bit_pattern::BitPattern;
use bedrock_declaration::value::integer::Integer;

#[declaration]
pub struct Variant {
    #[yaml(key = "encoding")]
    encoding: BitPattern,
    #[yaml(key = "descriptor_bytes")]
    descriptor_bytes: Option<Integer>,
}
