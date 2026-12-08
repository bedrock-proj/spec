pub mod sequence;

use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;
use bedrock_isa::declaration::memory::memory_order::MemoryOrder as InstructionOrder;

use crate::declaration::memory_order::order::sequence::Sequence;

#[declaration]
pub struct Order {
    #[yaml(key = "instruction_order")]
    instruction_order: Reference<InstructionOrder>,
    #[yaml(key = "load")]
    load: Sequence,
    #[yaml(key = "store")]
    store: Sequence,
    #[yaml(key = "fence")]
    fence: OrderedList<Reference<dyn AnyInstruction>>,
}
