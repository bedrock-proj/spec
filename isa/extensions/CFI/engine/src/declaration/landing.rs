use bedrock_declaration::declaration;
use bedrock_declaration::set::Set;
use bedrock_isa::declaration::instruction::Instruction;

#[declaration]
#[yaml(file = "landing.yaml")]
pub struct Landing {
    #[yaml(key = "instructions")]
    instructions: Set<Instruction>,
}
