pub mod number;

use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_isa::declaration::register::Register;

use crate::declaration::dwarf::number::Number;

#[declaration]
pub struct Dwarf {
    #[yaml(key = "return_address")]
    return_address: Reference<Register>,
    #[yaml(key = "numbers")]
    numbers: OrderedList<Number>,
}
