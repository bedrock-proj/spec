use crate::node::member::Member;
use crate::node::node::Node;
use crate::tree::node_path::NodePath;

/// What a thing's path is below the path of the node that holds it.
pub trait Placed {
    fn placed(node: &NodePath, name: &str) -> String;
}

/// A node is a child of the node that holds it.
impl<'d, N: Node<'d>> Placed for N {
    fn placed(node: &NodePath, name: &str) -> String {
        node.child(name)
    }
}

/// A member is not a node; it is written after a `#`.
impl<T: ?Sized> Placed for Member<'_, T> {
    fn placed(node: &NodePath, name: &str) -> String {
        node.member(name)
    }
}
