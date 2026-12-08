pub mod index;
pub mod indices;

use bedrock_declaration::declaration;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::cpuid::class::leaf::indices::Indices;

#[declaration(referable)]
pub struct Leaf {
    #[yaml(key = "leaf")]
    number: FieldValue,
    #[yaml(key = "description")]
    description: LatexText,
    #[child(file = "index.yaml")]
    indices: Option<Indices>,
}
