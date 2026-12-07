use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration]
pub struct FloatConstant {
    #[yaml(key = "value")]
    value: Integer,
    #[yaml(key = "s")]
    s: Integer,
    #[yaml(key = "d")]
    d: Integer,
    #[yaml(key = "description")]
    description: LatexText,
}
