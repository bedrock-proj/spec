pub mod sequence;
pub mod slot;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;

use crate::declaration::tlsdesc::sequence::Sequence;
use crate::declaration::tlsdesc::slot::Slot;

#[declaration]
pub struct Tlsdesc {
    #[yaml(key = "align")]
    align: Integer,
    #[yaml(key = "slots")]
    slots: ListCollection<Slot>,
    #[yaml(key = "sequences")]
    sequences: OrderedList<Sequence>,
}
