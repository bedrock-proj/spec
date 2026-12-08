use crate::module::Module;
use crate::node::keeps::Keeps;
use crate::tree::node_path::NodePath;

/// A node of the tree: it has a path, and keeps each module's declaration there (0092). It is the
/// first module's.
pub trait Node<'d>: Keeps<'d> {
    fn path(&self) -> &NodePath;

    fn module(&self) -> Module {
        self.declarations().module()
    }
}
