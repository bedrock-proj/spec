use bedrock_declaration::declaration;
use bedrock_declaration::set::Set;
use bedrock_declaration::value::boolean::Boolean;
use bedrock_declaration::value::field_value::FieldValue;

#[declaration]
pub struct NumberField {
    #[yaml(key = "allowed")]
    allowed: Option<Set<FieldValue>>,
    #[yaml(key = "value")]
    value: Option<FieldValue>,
    #[yaml(key = "tbd")]
    tbd: Option<Boolean>,
}
