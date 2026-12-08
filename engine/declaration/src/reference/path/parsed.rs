use crate::reference::path::Path;

/// The text of a `!ref` scalar read as a path. A relative one still lacks its base.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Parsed {
    /// A full path from the root of a tree, `isa/…`, `elf/…` or `c/abi/…`: always a
    /// [`Path::Absolute`].
    Absolute(Path),
    /// The text after `./`.
    Relative(String),
}

impl Parsed {
    /// The path, when the text is a full path.
    #[must_use]
    pub fn absolute(self) -> Option<Path> {
        match self {
            Self::Absolute(path) => Some(path),
            Self::Relative(_) => None,
        }
    }
}
