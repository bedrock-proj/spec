use bedrock_declaration::declaration;
use bedrock_isa::declaration::register::Register;

/// The registers code finds by what they do, not by name.
#[declaration]
pub struct Role {
    #[yaml(key = "fflags")]
    fflags: Register,
}
