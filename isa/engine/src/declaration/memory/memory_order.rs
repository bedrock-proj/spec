use bedrock_declaration::declaration;
use bedrock_declaration::map::Map;
use bedrock_declaration::table::entry::Entry;
use bedrock_declaration::table::field::Field as TableField;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration(referable)]
pub struct MemoryOrder {
    #[yaml(key = "encoding")]
    encoding: Map<TableField<MemoryOrder>, FieldValue>,
    #[yaml(key = "description")]
    description: LatexText,
}

impl Entry for MemoryOrder {
    fn codes(&self) -> Option<&Map<TableField<Self>, FieldValue>> {
        match self {
            Self::Literal(order) => Some(order.encoding()),
            Self::Reference(_) => None,
        }
    }
}
