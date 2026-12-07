use std::path::Path;

use crate::failure::failures::Failures;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;

/// A declaration that is the root of a file named by its type.
pub trait Declaration: FromYaml {
    const FILE: &'static str;

    /// Reads the file `FILE` in `directory`.
    ///
    /// # Errors
    /// Every failure in the file.
    fn read_from(directory: &Path) -> Result<Self, Failures> {
        Context::read_file(&directory.join(Self::FILE), None)
    }
}
