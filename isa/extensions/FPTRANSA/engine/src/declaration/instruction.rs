pub mod keys;

use bedrock_fp::declaration::instruction::form::payload::Payload;

use crate::declaration::instruction::keys::Keys;

pub type Instruction = bedrock_isa::declaration::instruction::Instruction<Payload, Keys>;
