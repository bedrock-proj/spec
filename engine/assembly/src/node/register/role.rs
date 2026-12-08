use bedrock_isa::declaration::register::Register as RegisterDeclaration;
use bedrock_isa::declaration::register::role::any_role::AnyRole;

use crate::module::Module;
use crate::name::register::role_registers::RoleRegisters;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;
use crate::tree::node_path::NodePath;

/// The registers a module names by what they do (`isa/registers/role`): one declaration of every
/// module's roles, the base's `flags` and FP's `fflags` (0092).
pub struct Role<'d> {
    declarations: Declarations<'d, dyn RoleRegisters>,
    path: NodePath,
}

impl<'d> Role<'d> {
    #[must_use]
    pub fn of(
        declaration: &'d (dyn RoleRegisters + 'static),
        path: NodePath,
        module: Module,
    ) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
        }
    }

    /// The role node of `assembled`: every module's roles join at one path (0092), so it is the
    /// one node kept as `dyn AnyRole`.
    #[must_use]
    pub fn find<'a>(assembled: &'a Assembled<'d>) -> Option<&'a Self> {
        Lookup::<dyn AnyRole>::paths(assembled.target_paths())
            .all()
            .first()
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d dyn AnyRole {
        self.declarations.first()
    }

    /// The register a module's roles name `flags`.
    #[must_use]
    pub fn flags(&self) -> Option<&'d RegisterDeclaration> {
        self.declarations
            .kept()
            .iter()
            .find_map(|&(declaration, _)| declaration.flags())
    }

    /// The register a module's roles name `fflags`.
    #[must_use]
    pub fn fflags(&self) -> Option<&'d RegisterDeclaration> {
        self.declarations
            .kept()
            .iter()
            .find_map(|&(declaration, _)| declaration.fflags())
    }
}

keeps!(Role, dyn RoleRegisters);
