use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::value::text::Assembly;

use crate::declaration::properties::property::bit::Bit;

#[declaration]
pub struct Form {
    #[yaml(key = "selector")]
    selector: Option<Bit>,
    #[yaml(key = "instructions")]
    instructions: OrderedList<Assembly>,
}
