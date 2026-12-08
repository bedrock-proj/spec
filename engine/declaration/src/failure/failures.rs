use miette::Diagnostic;
use thiserror::Error;

use crate::failure::Failure;

/// The failures of one stage, all of them: of reading by default, or of another stage's
/// `Failure` type (0043).
#[derive(Debug, Error, Diagnostic)]
#[error("{} failures", .failures.len())]
pub struct Failures<Item: Diagnostic + 'static = Failure> {
    #[related]
    failures: Vec<Item>,
}

impl<Item: Diagnostic + 'static> Default for Failures<Item> {
    fn default() -> Self {
        Self {
            failures: Vec::new(),
        }
    }
}

impl<Item: Diagnostic + 'static> Failures<Item> {
    pub fn push(&mut self, failure: Item) {
        self.failures.push(failure);
    }

    pub fn append(&mut self, mut other: Self) {
        self.failures.append(&mut other.failures);
    }

    /// Keeps the value, or records its failures.
    pub fn keep<T>(&mut self, result: Result<T, Self>) -> Option<T> {
        match result {
            Ok(value) => Some(value),
            Err(failures) => {
                self.append(failures);
                None
            }
        }
    }

    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.failures.is_empty()
    }

    #[must_use]
    pub fn failures(&self) -> &[Item] {
        &self.failures
    }

    /// `Ok(())` when nothing failed.
    ///
    /// # Errors
    /// The failures, when there are any.
    pub fn into_result(self) -> Result<(), Self> {
        if self.failures.is_empty() {
            Ok(())
        } else {
            Err(self)
        }
    }
}

impl<Item: Diagnostic + 'static> From<Item> for Failures<Item> {
    fn from(failure: Item) -> Self {
        Self {
            failures: vec![failure],
        }
    }
}
