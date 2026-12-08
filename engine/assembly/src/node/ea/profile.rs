pub mod form;

use bedrock_isa::declaration::ea::profile::any_profile::AnyProfile;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// An EA profile (`isa/ea/EA`), of any module.
pub struct Profile<'d> {
    declarations: Declarations<'d, dyn AnyProfile>,
    path: NodePath,
}

impl<'d> Profile<'d> {
    #[must_use]
    pub fn of(declaration: &'d (dyn AnyProfile + 'static), path: NodePath, module: Module) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d dyn AnyProfile {
        self.declarations.first()
    }
}

keeps!(Profile, dyn AnyProfile);
