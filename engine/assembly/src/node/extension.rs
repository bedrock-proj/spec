use bedrock_isa::declaration::extension::Extension as ExtensionDeclaration;

use crate::extension_module::ExtensionModule;
use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// An extension (`isa/extensions/FP`): the item of the base's list and the addition paired with
/// it. The node is the base's, as the list's item; the addition's children are the extension's,
/// in the extension's module, under `isa` (0043, 0092).
pub struct Extension<'d> {
    declarations: Declarations<'d, ExtensionDeclaration>,
    addition: &'d dyn ExtensionModule<'d>,
    path: NodePath,
}

impl<'d> Extension<'d> {
    #[must_use]
    pub fn of(
        declaration: &'d ExtensionDeclaration,
        addition: &'d dyn ExtensionModule<'d>,
        path: NodePath,
        module: Module,
    ) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            addition,
            path,
        }
    }

    /// The item of the base's list.
    #[must_use]
    pub fn declaration(&self) -> &'d ExtensionDeclaration {
        self.declarations.first()
    }

    #[must_use]
    pub fn addition(&self) -> &'d dyn ExtensionModule<'d> {
        self.addition
    }
}

keeps!(Extension, ExtensionDeclaration);
