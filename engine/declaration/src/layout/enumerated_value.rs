use bedrock_declaration::declaration;

use crate::value::integer::Integer;
use crate::value::text::Latex as LatexText;

#[declaration]
pub struct EnumeratedValue {
    #[yaml(key = "value")]
    value: Integer,
    #[yaml(key = "description")]
    description: LatexText,
}
