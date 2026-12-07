use bedrock_declaration::declaration;
use bedrock_declaration::layout::bit_layout::BitLayout;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration]
pub struct Descriptor {
    #[yaml(key = "title")]
    title: LatexText,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "layout")]
    layout: BitLayout<Kind>,
    #[yaml(key = "selector")]
    selector: Integer,
}

#[declaration]
#[yaml(tag = "kind")]
pub enum Kind {
    #[yaml(word = "selector")]
    Selector,
    #[yaml(word = "frame")]
    Frame,
    #[yaml(word = "next_table")]
    NextTable,
}
