use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::map::Map;
use bedrock_declaration::table::entry::Entry;
use bedrock_declaration::table::field::Field as TableField;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_declaration::value::name::Name;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration]
pub struct ConditionCode {
    #[yaml(key = "encoding")]
    encoding: Map<TableField<ConditionCode>, FieldValue>,
    #[yaml(key = "aliases")]
    aliases: Option<OrderedList<Name>>,
    #[yaml(key = "description")]
    description: LatexText,
}

impl Entry for ConditionCode {
    fn codes(&self) -> Option<&Map<TableField<Self>, FieldValue>> {
        Some(self.encoding())
    }
}
