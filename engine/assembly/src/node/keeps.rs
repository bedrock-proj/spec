use crate::node::declarations::Declarations;

/// A node or member: it keeps each module's declaration at its path (0092).
pub trait Keeps<'d> {
    /// The type it keeps declarations as: a node kind's declaration type, a member's, or a trait
    /// they implement.
    type Declaration: ?Sized + 'd;

    fn declarations(&self) -> &Declarations<'d, Self::Declaration>;

    fn declarations_mut(&mut self) -> &mut Declarations<'d, Self::Declaration>;
}

/// The `Keeps` and `Node` impls of the node kind `$node`, whose field `declarations` keeps each
/// module's `$declaration` and whose field `path` is its path (0092).
macro_rules! keeps {
    ($node:ident, $declaration:ty) => {
        impl<'d> $crate::node::keeps::Keeps<'d> for $node<'d> {
            type Declaration = $declaration;

            fn declarations(&self) -> &$crate::node::declarations::Declarations<'d, $declaration> {
                &self.declarations
            }

            fn declarations_mut(
                &mut self,
            ) -> &mut $crate::node::declarations::Declarations<'d, $declaration> {
                &mut self.declarations
            }
        }

        impl<'d> $crate::node::node::Node<'d> for $node<'d> {
            fn path(&self) -> &$crate::tree::node_path::NodePath {
                &self.path
            }
        }
    };
}

pub(crate) use keeps;
