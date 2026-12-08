use bedrock_declaration::declaration;
use bedrock_isa::declaration::register::Register;
use bedrock_isa::declaration::register::role::any_role::AnyRole;

/// The registers code finds by what they do, not by name.
#[declaration]
pub struct Role {
    #[yaml(key = "fflags")]
    fflags: Register,
}

impl AnyRole for Role {}
