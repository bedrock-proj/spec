use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;
use bedrock_declaration::value::boolean::Boolean;
use bedrock_declaration::value::field_value::FieldValue;

use crate::declaration::instruction::operand::Operand;
use crate::declaration::instruction::operand::width::Width;

#[declaration]
pub struct ImmediateField {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "signed")]
    signed: Boolean,
    #[yaml(key = "width")]
    width: Option<Reference<dyn Width>>,
    #[yaml(key = "value")]
    value: Option<Value>,
    #[yaml(key = "allowed")]
    allowed: Option<Set<FieldValue>>,
}

#[declaration]
pub enum Value {
    #[yaml(word = "bitmap")]
    Bitmap,
    #[yaml(word = "enumeration")]
    Enumeration,
}
