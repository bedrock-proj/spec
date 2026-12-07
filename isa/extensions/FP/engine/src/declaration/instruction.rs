pub mod fflags;
pub mod form;
pub mod keys;

use crate::declaration::instruction::form::payload::Payload;
use crate::declaration::instruction::keys::Keys;

pub type Instruction = bedrock_isa::declaration::instruction::Instruction<Payload, Keys>;
