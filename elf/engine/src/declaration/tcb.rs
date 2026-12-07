pub mod slot;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;

use crate::declaration::tcb::slot::Slot;

#[declaration]
pub struct Tcb {
    #[yaml(key = "align")]
    align: Integer,
    #[yaml(key = "slots")]
    slots: ListCollection<Slot>,
}
