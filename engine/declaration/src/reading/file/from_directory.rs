use std::path::Path;

use crate::failure::failures::Failures;
use crate::failure::place::Place;

/// A child read from a list file and the item file of a directory for each name in it
/// (`#[child(list, item)]`).
pub trait FromDirectory: Sized {
    /// `asked_at` is the place of the record that asks for the list, or nothing when a root asks,
    /// which read no YAML (0091).
    ///
    /// # Errors
    /// Every failure in the list file and the item files.
    fn read_directory(
        directory: &Path,
        list: &str,
        item: &str,
        asked_at: Option<&Place>,
    ) -> Result<Self, Failures>;
}

impl<T: FromDirectory> FromDirectory for Option<T> {
    fn read_directory(
        directory: &Path,
        list: &str,
        item: &str,
        asked_at: Option<&Place>,
    ) -> Result<Self, Failures> {
        if directory.join(list).is_file() {
            T::read_directory(directory, list, item, asked_at).map(Some)
        } else {
            Ok(None)
        }
    }
}
