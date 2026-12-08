pub mod any_size;

use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::declaration;
use bedrock_declaration::map::Map;
use bedrock_declaration::table::entry::Entry;
use bedrock_declaration::table::field::Field as TableField;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration(referable)]
pub struct Size<Keys = ()> {
    #[yaml(key = "title")]
    title: LatexText,
    #[yaml(key = "bytes")]
    bytes: Integer,
    #[yaml(key = "encoding")]
    encoding: Map<TableField<Size<Keys>>, FieldValue>,
    #[yaml(flatten)]
    keys: Keys,
}

impl<Keys: Declared> Entry for Size<Keys> {
    fn codes(&self) -> Option<&Map<TableField<Self>, FieldValue>> {
        match self {
            Self::Literal(size) => Some(size.encoding()),
            Self::Reference(_) => None,
        }
    }
}
