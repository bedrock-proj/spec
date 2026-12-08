/// The `Placed` impl of the ABI node kind `$node`: a node is a child of the node that holds it,
/// as an ISA node is (0090).
#[macro_export]
macro_rules! abi_child {
    ($node:ident) => {
        impl $crate::tree::placed::Placed for $node<'_> {
            fn placed(holder: &$crate::tree::node_path::NodePath, name: &str) -> String {
                holder.child(name)
            }
        }
    };
}

pub use crate::abi_child as child;
