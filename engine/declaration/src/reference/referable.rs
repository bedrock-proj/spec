use crate::reference::path::Path;

/// A place that may hold a reference: the path of the one it holds.
pub trait Referable {
    /// The path when the place holds a reference, `None` when it holds its value.
    fn path(&self) -> Option<&Path>;
}
