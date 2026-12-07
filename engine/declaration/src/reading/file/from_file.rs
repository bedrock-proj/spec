use std::path::Path;

use crate::failure::failures::Failures;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;

/// A child read from a file of its own (`#[child(part)]`).
pub trait FromFile: Sized {
    /// # Errors
    /// Every failure in the file, or that a required file is missing.
    fn read_file(path: &Path, asked_at: &Place) -> Result<Self, Failures>;
}

impl<T: FromYaml> FromFile for T {
    fn read_file(path: &Path, asked_at: &Place) -> Result<Self, Failures> {
        Context::read_file(path, Some(asked_at))
    }
}

impl<T: FromYaml> FromFile for Option<T> {
    fn read_file(path: &Path, asked_at: &Place) -> Result<Self, Failures> {
        Context::read_optional_file(path, Some(asked_at))
    }
}
