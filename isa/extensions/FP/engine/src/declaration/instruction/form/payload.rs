pub mod float_constant_payload;

use crate::declaration::instruction::form::payload::float_constant_payload::FloatConstantPayload;
use bedrock_declaration::declaration;

#[declaration]
#[yaml(tag = "kind")]
pub enum Payload {
    Base(bedrock_isa::declaration::instruction::form::payload::Payload),
    #[yaml(word = "float_constant")]
    FloatConstant(FloatConstantPayload),
}
