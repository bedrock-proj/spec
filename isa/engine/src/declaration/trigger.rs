pub mod slot;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;

use crate::declaration::trigger::slot::Slot;

#[declaration]
#[yaml(file = "trigger.yaml")]
pub struct Trigger {
    #[yaml(key = "slots")]
    slots: ListCollection<Slot>,
}
