use miette::Diagnostic;
use thiserror::Error;

use crate::failure::Failure;

#[derive(Debug, Default, Error, Diagnostic)]
#[error("{} failures", .failures.len())]
pub struct Failures {
    #[related]
    failures: Vec<Failure>,
}

impl Failures {
    pub fn push(&mut self, failure: Failure) {
        self.failures.push(failure);
    }

    pub fn append(&mut self, mut other: Failures) {
        self.failures.append(&mut other.failures);
    }

    /// Keeps the value, or records its failures.
    pub fn keep<T>(&mut self, result: Result<T, Failures>) -> Option<T> {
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
    pub fn failures(&self) -> &[Failure] {
        &self.failures
    }

    /// `Ok(())` when nothing failed.
    ///
    /// # Errors
    /// The failures, when there are any.
    pub fn into_result(self) -> Result<(), Failures> {
        if self.failures.is_empty() {
            Ok(())
        } else {
            Err(self)
        }
    }
}

impl From<Failure> for Failures {
    fn from(failure: Failure) -> Self {
        Self {
            failures: vec![failure],
        }
    }
}
