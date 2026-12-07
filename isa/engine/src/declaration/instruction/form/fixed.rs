pub mod next_instruction_fixed;
pub mod register_fixed;
pub mod size_fixed;
pub mod value_fixed;

use crate::declaration::instruction::form::fixed::next_instruction_fixed::NextInstructionFixed;
use crate::declaration::instruction::form::fixed::register_fixed::RegisterFixed;
use crate::declaration::instruction::form::fixed::size_fixed::SizeFixed;
use crate::declaration::instruction::form::fixed::value_fixed::ValueFixed;
use bedrock_declaration::declaration;

#[declaration]
pub enum Fixed {
    #[yaml(key = "size")]
    Size(SizeFixed),
    #[yaml(key = "register")]
    Register(RegisterFixed),
    #[yaml(key = "value")]
    Value(ValueFixed),
    #[yaml(key = "next_instruction")]
    NextInstruction(NextInstructionFixed),
}
