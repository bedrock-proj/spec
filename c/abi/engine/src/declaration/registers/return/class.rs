use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;
use bedrock_declaration::value::integer::Integer;
use bedrock_isa::declaration::register::Register;

#[declaration(referable)]
pub struct Class {
    #[yaml(key = "registers")]
    registers: Set<Reference<Register>>,
    #[yaml(key = "max_bytes")]
    max_bytes: Option<Integer>,
}
