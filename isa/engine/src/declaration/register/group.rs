use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::set::range::Range;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Format as FormatText;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::register::Register;

#[declaration]
#[yaml(file = "group.yaml")]
pub struct Group {
    #[yaml(key = "title")]
    title: LatexText,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "width")]
    width: Width,
    #[yaml(key = "notation")]
    notation: Option<Notation>,
    #[child(list = "register.yaml")]
    registers: DirectoryCollection<Register, FormatText<Range<Integer>>>,
}

#[declaration]
pub struct Notation {
    #[yaml(key = "single")]
    single: LatexText,
    #[yaml(key = "pair")]
    pair: Option<LatexText>,
}

#[declaration]
pub enum Width {
    Value(Integer),
    #[yaml(word = "implementation")]
    Implementation,
}
