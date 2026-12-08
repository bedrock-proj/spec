use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;
use bedrock_isa::declaration::register::Register;

#[declaration]
pub struct Preservation {
    #[yaml(key = "preserved")]
    preserved: Set<Reference<Register>>,
    #[yaml(key = "volatile")]
    volatile: Set<Reference<Register>>,
}
