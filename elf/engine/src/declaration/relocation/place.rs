pub mod instruction_place;

use bedrock_declaration::declaration;

use crate::declaration::relocation::place::instruction_place::InstructionPlace;

#[declaration]
pub enum Place {
    #[yaml(word = "data")]
    Data,
    #[yaml(word = "relocation")]
    Relocation,
    Instruction(InstructionPlace),
}
