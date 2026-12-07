use bedrock_declaration::declaration;
use bedrock_declaration::value::text::Math as LatexMath;

#[declaration]
pub struct RangeProperty {
    #[yaml(key = "range")]
    range: LatexMath,
}
