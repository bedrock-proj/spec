use bedrock_declaration::declaration;
use bedrock_declaration::set::Set;
use bedrock_declaration::value::integer::Integer;

use crate::declaration::record::Slot;

#[declaration]
pub struct PresenceField {
    #[yaml(key = "slots")]
    slots: Set<Slot>,
    #[yaml(key = "initial")]
    initial: Integer,
}
