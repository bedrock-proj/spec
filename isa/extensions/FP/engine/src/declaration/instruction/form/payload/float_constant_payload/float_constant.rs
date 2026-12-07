use bedrock_declaration::declaration;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration]
pub struct FloatConstant {
    #[yaml(key = "value")]
    value: FieldValue,
    #[yaml(key = "s")]
    s: FieldValue,
    #[yaml(key = "d")]
    d: FieldValue,
    #[yaml(key = "description")]
    description: LatexText,
}
