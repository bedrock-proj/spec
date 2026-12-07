pub mod number_field;

use bedrock_declaration::declaration;
use bedrock_declaration::layout::bit_layout::BitLayout;
use bedrock_declaration::set::Set;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::cpuid::class::leaf::index::number_field::NumberField;

#[declaration]
#[yaml(file = "index.yaml")]
pub struct Index {
    #[yaml(key = "index")]
    index: Set<FieldValue>,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "layout")]
    layout: BitLayout<Kind>,
}

#[declaration]
#[yaml(tag = "kind")]
pub enum Kind {
    #[yaml(word = "number")]
    Number(NumberField),
    #[yaml(word = "predicate")]
    Predicate,
}
