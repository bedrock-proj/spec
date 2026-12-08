pub mod kind;

use bedrock_declaration::failure::place::Place;
use derive_getters::Getters;
use miette::{Diagnostic, LabeledSpan, SourceCode};
use thiserror::Error;

use crate::failure::kind::Kind;

/// A failure of the assembly, at the place in a file that caused it (0050).
#[derive(Debug, Error, Getters)]
#[error("{kind}")]
pub struct Failure {
    kind: Kind,
    place: Option<Place>,
}

impl Failure {
    #[must_use]
    pub fn new(kind: Kind, place: Option<Place>) -> Self {
        Self { kind, place }
    }
}

impl Diagnostic for Failure {
    fn source_code(&self) -> Option<&dyn SourceCode> {
        self.place
            .as_ref()
            .map(|place| place.source() as &dyn SourceCode)
    }

    fn labels(&self) -> Option<Box<dyn Iterator<Item = LabeledSpan> + '_>> {
        self.place
            .as_ref()
            .map(|place| Box::new(std::iter::once(LabeledSpan::underline(*place.span()))) as Box<_>)
    }
}
