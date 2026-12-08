/// What `#[declaration(...)]` marks a type as.
#[derive(Default, Clone, Copy)]
#[expect(
    clippy::struct_excessive_bools,
    reason = "each is a word the attribute takes or not"
)]
pub struct Marks {
    /// Read from one scalar.
    pub scalar: bool,
    /// Some place points at it as declared elsewhere.
    pub referable: bool,
    /// It has no file of its own (0091).
    pub root: bool,
    /// It is handed to the builder, which keeps it at the path it is walked at, and so is its
    /// addition, which the builder joins to it (0048).
    pub joined: bool,
}
