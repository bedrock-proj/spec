use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;

use crate::declaration::instruction;

#[declaration(root)]
pub struct Instructions<Instruction = instruction::Instruction> {
    #[child(
        directory = "instructions",
        list = "instruction.yaml",
        item = "instruction.yaml"
    )]
    instructions: DirectoryCollection<Instruction>,
}
