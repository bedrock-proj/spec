use derive_getters::Getters;

use crate::tree::node_path::NodePath;
use crate::tree::placed::Placed;

/// A part of an ABI node that is not a node: its declaration, and the node that holds it (0043).
/// It has no module: an ABI's declarations are its own (0049).
#[derive(Getters)]
pub struct Member<'d, Target: ?Sized> {
    declaration: &'d Target,
    holder: NodePath,
}

impl<'d, Target: ?Sized> Member<'d, Target> {
    #[must_use]
    pub fn of(declaration: &'d Target, holder: NodePath) -> Self {
        Self {
            declaration,
            holder,
        }
    }
}

/// A member is not a node; it is written after a `#`.
impl<Target: ?Sized> Placed for Member<'_, Target> {
    fn placed(node: &NodePath, name: &str) -> String {
        node.member(name)
    }
}
