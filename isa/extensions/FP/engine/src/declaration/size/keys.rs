use bedrock_declaration::declaration;
use bedrock_isa::declaration::data_format::Format;

/// What FP's size table adds to a size entry: the format of a value of that size.
#[declaration]
pub struct Keys {
    #[yaml(key = "format")]
    format: Format,
}
