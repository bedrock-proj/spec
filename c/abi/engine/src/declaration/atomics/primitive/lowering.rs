pub mod pattern;

use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;

use crate::declaration::atomics::primitive::lowering::pattern::Pattern;

#[declaration]
pub struct Lowering {
    #[yaml(key = "pattern")]
    pattern: Option<Pattern>,
    #[yaml(key = "instruction")]
    instruction: Reference<dyn AnyInstruction>,
}
