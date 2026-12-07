use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;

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
    #[yaml(word = "implementation")]
    Implementation,
    #[yaml(word = "platform")]
    Platform,
}

#[declaration]
pub enum WarmResetValue {
    Value(Integer),
    #[yaml(word = "implementation")]
    Implementation,
    #[yaml(word = "preserve")]
    Preserve,
}
