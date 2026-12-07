use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::value::text::Latex as LatexText;
use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;

#[declaration]
pub struct Rmw {
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "instruction")]
    instruction: Reference<dyn AnyInstruction>,
}
