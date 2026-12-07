use bedrock_declaration::declaration;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration]
pub struct Slot {
    #[yaml(key = "description")]
    description: LatexText,
}
