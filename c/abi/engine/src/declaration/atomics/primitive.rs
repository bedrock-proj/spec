pub mod lowering;

use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::atomics::primitive::lowering::Lowering;

#[declaration]
pub struct Primitive {
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "lowering")]
    lowering: Lowering,
    #[yaml(key = "alternatives")]
    alternatives: Option<OrderedList<Lowering>>,
}
