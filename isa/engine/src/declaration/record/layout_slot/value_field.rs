use crate::declaration::register::Register;
use bedrock_declaration::declaration;

#[declaration]
pub struct ValueField {
    #[yaml(key = "state")]
    state: Register,
}
