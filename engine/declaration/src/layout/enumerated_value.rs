use bedrock_declaration::declaration;

use crate::value::field_value::FieldValue;
use crate::value::text::Latex as LatexText;

#[declaration(referable)]
pub struct EnumeratedValue {
    #[yaml(key = "value")]
    value: FieldValue,
    #[yaml(key = "description")]
    description: LatexText,
}
