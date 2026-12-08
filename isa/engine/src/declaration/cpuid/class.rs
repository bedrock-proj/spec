pub mod leaf;
pub mod leaves;

use bedrock_declaration::declaration;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::cpuid::class::leaves::Leaves;

#[declaration]
pub struct Class {
    #[yaml(key = "value")]
    number: FieldValue,
    #[yaml(key = "description")]
    description: LatexText,
    #[child(file = "leaf.yaml")]
    leaves: Leaves,
}
