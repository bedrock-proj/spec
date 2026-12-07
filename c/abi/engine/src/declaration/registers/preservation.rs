use bedrock_declaration::declaration;
use bedrock_declaration::set::Set;
use bedrock_isa::declaration::register::Register;

#[declaration]
pub struct Preservation {
    #[yaml(key = "preserved")]
    preserved: Set<Register>,
    #[yaml(key = "volatile")]
    volatile: Set<Register>,
}
