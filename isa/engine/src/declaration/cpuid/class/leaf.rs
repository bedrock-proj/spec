pub mod index;
pub mod indices;

use bedrock_declaration::declaration;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::cpuid::class::leaf::indices::Indices;

#[declaration]
#[yaml(file = "leaf.yaml")]
pub struct Leaf {
    #[yaml(key = "leaf")]
    number: FieldValue,
    #[yaml(key = "description")]
    description: LatexText,
    #[child(part = "index")]
    indices: Option<Indices>,
}
