pub mod forms;

use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;

use crate::declaration::call_relocation::forms::Forms;

#[declaration]
pub struct CallRelocation {
    #[yaml(key = "instruction")]
    instruction: Reference<dyn AnyInstruction>,
    #[yaml(key = "forms")]
    forms: Forms,
}
