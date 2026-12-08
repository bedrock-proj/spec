use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;
use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;

#[declaration]
pub struct Landing {
    #[yaml(key = "instructions")]
    instructions: Set<Reference<dyn AnyInstruction>>,
}
