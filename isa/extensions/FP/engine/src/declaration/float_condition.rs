use bedrock_declaration::declaration;
use bedrock_declaration::map::Map;
use bedrock_declaration::table::entry::Entry;
use bedrock_declaration::table::field::Field as TableField;
use bedrock_declaration::value::bit_string::BitString;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration]
pub struct FloatCondition {
    #[yaml(key = "encoding")]
    encoding: Map<TableField<FloatCondition>, BitString>,
    #[yaml(key = "description")]
    description: LatexText,
}

impl Entry for FloatCondition {}
