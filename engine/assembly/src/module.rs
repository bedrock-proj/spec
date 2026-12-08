/// Where a declaration comes from: the base or one extension.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Module {
    Base,
    /// The number of the extension in the order of the modules.
    Extension(usize),
}
