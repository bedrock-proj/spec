/// A tree an ABI sees: whether a node or member of any type is at a path, in it or in a tree below
/// it. A path held as another type than a reference's target is no `NoTarget` but `WrongKind`.
pub trait Holds {
    fn holds(&self, path: &str) -> bool;
}
