use bedrock_declaration::declaration;
use bedrock_declaration::set::Set;

use crate::declaration::register::Register;

#[declaration]
pub struct RegistersSlot {
    #[yaml(key = "registers")]
    registers: Set<Register>,
}
