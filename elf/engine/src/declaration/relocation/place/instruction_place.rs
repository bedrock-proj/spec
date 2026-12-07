pub mod operand;

use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;
use bedrock_isa::declaration::ea::profile::form::any_form::AnyForm;
use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;

use crate::declaration::relocation::place::instruction_place::operand::Operand;

#[declaration]
pub struct InstructionPlace {
    #[yaml(key = "form")]
    form: Option<Reference<dyn AnyForm>>,
    #[yaml(key = "operand")]
    operand: Option<Operand>,
    #[yaml(key = "instruction")]
    instruction: Option<Reference<dyn AnyInstruction>>,
    #[yaml(key = "instructions")]
    instructions: Option<Set<Reference<dyn AnyInstruction>>>,
}
