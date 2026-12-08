use std::path::Path;

use crate::failure::failures::Failures;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;

/// A child read from a file of its own (`#[child(part)]`).
pub trait FromFile: Sized {
    /// `asked_at` is the place of the record that asks for the file, or nothing when a root
    /// asks, which read no YAML (0091).
    ///
    /// # Errors
    /// Every failure in the file, or that a required file is missing.
    fn read_file(path: &Path, asked_at: Option<&Place>) -> Result<Self, Failures>;
}

impl<T: FromYaml> FromFile for T {
    fn read_file(path: &Path, asked_at: Option<&Place>) -> Result<Self, Failures> {
        Context::read_file(path, asked_at)
    }
}

impl<T: FromYaml> FromFile for Option<T> {
    fn read_file(path: &Path, asked_at: Option<&Place>) -> Result<Self, Failures> {
        Context::read_optional_file(path, asked_at)
    }
}
