pub mod any_role;

use bedrock_declaration::declaration;

use crate::declaration::register::Register;

/// The registers code finds by what they do, not by name.
#[declaration]
pub struct Role {
    #[yaml(key = "flags")]
    flags: Register,
}
