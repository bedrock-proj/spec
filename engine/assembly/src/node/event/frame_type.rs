use bedrock_isa::declaration::event::frame_type::FrameType as FrameTypeDeclaration;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// A frame type (`isa/event/frame_types/ERROR`).
pub struct FrameType<'d> {
    declarations: Declarations<'d, FrameTypeDeclaration>,
    path: NodePath,
}

impl<'d> FrameType<'d> {
    #[must_use]
    pub fn of(declaration: &'d FrameTypeDeclaration, path: NodePath, module: Module) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d FrameTypeDeclaration {
        self.declarations.first()
    }
}

keeps!(FrameType, FrameTypeDeclaration);
