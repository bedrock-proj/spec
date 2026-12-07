use crate::declaration::record::Record;
use crate::declaration::register::Register;
use bedrock_declaration::declaration;

#[declaration]
pub struct Implicit {
    #[yaml(key = "kind")]
    kind: Kind,
    #[yaml(key = "register")]
    register: Option<Register>,
    #[yaml(key = "record")]
    record: Option<Record>,
    #[yaml(key = "access")]
    access: Option<Access>,
    #[yaml(key = "address")]
    address: Option<Address>,
}

#[declaration]
pub enum Kind {
    #[yaml(word = "memory")]
    Memory,
    #[yaml(word = "register")]
    Register,
    #[yaml(word = "stack")]
    Stack,
}

#[declaration]
pub enum Access {
    #[yaml(word = "read")]
    Read,
    #[yaml(word = "write")]
    Write,
}

#[declaration]
pub enum Address {
    #[yaml(word = "record")]
    Record,
}
