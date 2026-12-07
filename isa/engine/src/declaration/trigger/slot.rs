use bedrock_declaration::declaration;
use bedrock_declaration::layout::bit_layout::BitLayout;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration]
pub struct Slot {
    #[yaml(key = "bank")]
    bank: Integer,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "layout")]
    layout: Option<BitLayout>,
}
