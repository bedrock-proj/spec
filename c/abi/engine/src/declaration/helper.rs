pub mod operator;

use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::helper::operator::Operator;
use crate::declaration::types::r#type::Type;

#[declaration]
#[yaml(file = "helper.yaml")]
pub struct Helper {
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "operator")]
    operator: Operator,
    #[yaml(key = "returns", base = "c/abi/types")]
    returns: Type,
    #[yaml(key = "parameters", base = "c/abi/types")]
    parameters: OrderedList<Type>,
}
