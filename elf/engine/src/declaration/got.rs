pub mod relaxation;
pub mod slot;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;

use crate::declaration::got::relaxation::Relaxation;
use crate::declaration::got::slot::Slot;

#[declaration]
pub struct Got {
    #[yaml(key = "align")]
    align: Integer,
    #[yaml(key = "slots")]
    slots: ListCollection<Slot>,
    #[yaml(key = "relaxations")]
    relaxations: OrderedList<Relaxation>,
}
