use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::set::range::Range;
use bedrock_declaration::table::field::Field as TableField;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Format as FormatText;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::register::Register;

#[declaration(referable)]
pub struct Group {
    #[yaml(key = "title")]
    title: LatexText,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "width")]
    width: Width,
    #[members]
    #[yaml(key = "fields")]
    fields: Option<ListCollection<TableField<Register>>>,
    #[child(list = "register.yaml", item = "register.yaml")]
    registers: DirectoryCollection<Register, FormatText<Range<Integer>>>,
}

#[declaration]
pub enum Width {
    Value(Integer),
    #[yaml(word = "implementation")]
    Implementation,
}
