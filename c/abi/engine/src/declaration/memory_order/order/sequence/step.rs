use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;

#[declaration]
pub enum Step {
    #[yaml(word = "access")]
    Access,
    Instruction(Reference<dyn AnyInstruction>),
}
