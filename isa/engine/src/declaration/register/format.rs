use bedrock_declaration::declaration;
use bedrock_declaration::layout::bit_layout::BitLayout;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration]
#[yaml(file = "format.yaml")]
pub struct Format {
    #[yaml(key = "title")]
    title: LatexText,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "layout")]
    layout: BitLayout,
}
