use bedrock_isa::declaration::data_format::Format as FormatDeclaration;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// A data format (`isa/data_formats/EVENT_CODE`).
pub struct Format<'d> {
    declarations: Declarations<'d, FormatDeclaration>,
    path: NodePath,
}

impl<'d> Format<'d> {
    #[must_use]
    pub fn of(declaration: &'d FormatDeclaration, path: NodePath, module: Module) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d FormatDeclaration {
        self.declarations.first()
    }
}

keeps!(Format, FormatDeclaration);
