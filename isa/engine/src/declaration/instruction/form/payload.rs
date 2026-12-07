pub mod control_register_payload;
pub mod cpuid_index_payload;
pub mod displacement_payload;
pub mod immediate_payload;

use crate::declaration::instruction::form::payload::control_register_payload::ControlRegisterPayload;
use crate::declaration::instruction::form::payload::cpuid_index_payload::CpuidIndexPayload;
use crate::declaration::instruction::form::payload::displacement_payload::DisplacementPayload;
use crate::declaration::instruction::form::payload::immediate_payload::ImmediatePayload;
use bedrock_declaration::declaration;

#[declaration]
#[yaml(tag = "kind")]
pub enum Payload {
    #[yaml(word = "control_register")]
    ControlRegister(ControlRegisterPayload),
    #[yaml(word = "cpuid_index")]
    CpuidIndex(CpuidIndexPayload),
    #[yaml(word = "displacement")]
    Displacement(DisplacementPayload),
    #[yaml(word = "immediate")]
    Immediate(ImmediatePayload),
}
