use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::value::integer::Integer;

use crate::declaration::register::Register;

#[declaration]
#[yaml(shorthand)]
pub struct Reset {
    #[yaml(key = "cold")]
    cold: ColdResetValue,
    #[yaml(key = "warm")]
    warm: WarmResetValue,
}

#[declaration]
pub enum ColdResetValue {
    Value(Integer),
    /// The value the register holds.
    #[yaml(reference)]
    Register(Reference<Register>),
    #[yaml(word = "implementation")]
    Implementation,
    #[yaml(word = "platform")]
    Platform,
}

#[declaration]
pub enum WarmResetValue {
    Value(Integer),
    /// The value the register holds.
    #[yaml(reference)]
    Register(Reference<Register>),
    #[yaml(word = "implementation")]
    Implementation,
    #[yaml(word = "preserve")]
    Preserve,
}
