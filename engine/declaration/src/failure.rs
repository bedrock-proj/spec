pub mod failures;
pub mod kind;
pub mod place;

use derive_getters::Getters;
use miette::{Diagnostic, LabeledSpan, SourceCode};
use saphyr::MarkedYamlOwned;
use thiserror::Error;

use crate::failure::kind::Kind;
use crate::failure::place::Place;
use crate::reading::context::Context;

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

    #[must_use]
    pub fn at(yaml: &MarkedYamlOwned, context: &Context, kind: Kind) -> Self {
        Self::new(kind, Some(context.place(yaml)))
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
