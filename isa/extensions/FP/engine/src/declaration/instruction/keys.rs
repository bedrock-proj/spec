use crate::declaration::instruction::fflags::Fflags;
use bedrock_declaration::declaration;

#[declaration]
pub struct Keys {
    #[yaml(key = "fflags")]
    fflags: Option<Fflags>,
}
