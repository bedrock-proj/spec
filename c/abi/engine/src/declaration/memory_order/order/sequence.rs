pub mod step;

use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;

use crate::declaration::memory_order::order::sequence::step::Step;

#[declaration]
pub enum Sequence {
    #[yaml(word = "unavailable")]
    Unavailable,
    Steps(OrderedList<Step>),
}
