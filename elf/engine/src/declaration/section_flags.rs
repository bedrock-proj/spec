use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::layout::enumerated_value::EnumeratedValue;

#[declaration]
pub struct SectionFlags {
    #[yaml(key = "flags")]
    flags: ListCollection<EnumeratedValue>,
}
