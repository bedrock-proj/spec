#[declaration]
pub enum Kind {
    Base(bedrock_isa::declaration::ea::profile::form::kind::Kind),
    #[yaml(word = "float_immediate")]
    FloatImmediate,
}
use bedrock_declaration::declaration;
