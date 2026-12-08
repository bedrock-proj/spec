use std::sync::Arc;

use derive_getters::Getters;
use miette::{NamedSource, SourceSpan};

/// A span of a file's text. Every place in one file shares that file's source.
#[derive(Debug, Clone, Getters)]
pub struct Place {
    #[getter(skip)]
    source: Arc<NamedSource<Arc<str>>>,
    span: SourceSpan,
}

impl Place {
    #[must_use]
    pub fn new(source: Arc<NamedSource<Arc<str>>>, span: SourceSpan) -> Self {
        Self { source, span }
    }

    /// The file's name and text.
    #[must_use]
    pub fn source(&self) -> &NamedSource<Arc<str>> {
        &self.source
    }
}
