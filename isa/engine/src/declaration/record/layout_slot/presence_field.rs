use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;
use bedrock_declaration::value::field_value::FieldValue;

use crate::declaration::record::Slot;

#[declaration]
pub struct PresenceField {
    #[yaml(key = "slots")]
    slots: Set<Reference<Slot>>,
    #[yaml(key = "initial")]
    initial: FieldValue,
}
