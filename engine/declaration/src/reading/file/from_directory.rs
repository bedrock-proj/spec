use std::path::Path;

use crate::failure::failures::Failures;
use crate::failure::place::Place;

/// A child read from a list file and a directory for each name in it (`#[child(list)]`).
pub trait FromDirectory: Sized {
    /// # Errors
    /// Every failure in the list file and the item files.
    fn read_directory(directory: &Path, list: &str, asked_at: &Place) -> Result<Self, Failures>;
}

impl<T: FromDirectory> FromDirectory for Option<T> {
    fn read_directory(directory: &Path, list: &str, asked_at: &Place) -> Result<Self, Failures> {
        if directory.join(list).is_file() {
            T::read_directory(directory, list, asked_at).map(Some)
        } else {
            Ok(None)
        }
    }
}
