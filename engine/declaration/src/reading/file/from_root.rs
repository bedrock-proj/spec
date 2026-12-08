use std::path::Path;

use crate::failure::failures::Failures;

/// A declaration with no file of its own, which holds only children (`#[declaration(root)]`,
/// 0042): `isa/`, `elf/`, `c/abi/` and an extension's directory. It read no YAML, so it keeps no
/// place, and a failure of a child it asks for has none (0091).
pub trait FromRoot: Sized {
    /// Reads each child from its files under `directory`.
    ///
    /// # Errors
    /// Every failure in the children's files, or that a required file is missing.
    fn read_root(directory: &Path) -> Result<Self, Failures>;
}
