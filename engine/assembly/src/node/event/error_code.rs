use bedrock_isa::declaration::event::error_code::ErrorCode as ErrorCodeDeclaration;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// An error code: of the list (`isa/event/error_codes/PAGE`) or of an event.
pub struct ErrorCode<'d> {
    declarations: Declarations<'d, ErrorCodeDeclaration>,
    path: NodePath,
}

impl<'d> ErrorCode<'d> {
    #[must_use]
    pub fn of(declaration: &'d ErrorCodeDeclaration, path: NodePath, module: Module) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d ErrorCodeDeclaration {
        self.declarations.first()
    }
}

keeps!(ErrorCode, ErrorCodeDeclaration);
