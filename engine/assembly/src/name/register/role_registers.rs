use bedrock_fp::declaration::register::role::Role as FpRoleDeclaration;
use bedrock_isa::declaration::register::Register as RegisterDeclaration;
use bedrock_isa::declaration::register::role::Role as RoleDeclaration;
use bedrock_isa::declaration::register::role::any_role::AnyRole;

/// The roles of any module, as the role node keeps them: the registers it names by what they do.
/// The role node is one declaration of every module's roles (0092), so each module's declaration
/// gives the registers it names and nothing for the others.
pub trait RoleRegisters: AnyRole {
    /// The register whose layout the letters of an instruction's `flags` name.
    fn flags(&self) -> Option<&RegisterDeclaration> {
        None
    }

    /// The register whose layout the letters of an FP instruction's `fflags` name.
    fn fflags(&self) -> Option<&RegisterDeclaration> {
        None
    }
}

impl RoleRegisters for RoleDeclaration {
    fn flags(&self) -> Option<&RegisterDeclaration> {
        Some(RoleDeclaration::flags(self))
    }
}

impl RoleRegisters for FpRoleDeclaration {
    fn fflags(&self) -> Option<&RegisterDeclaration> {
        Some(FpRoleDeclaration::fflags(self))
    }
}
