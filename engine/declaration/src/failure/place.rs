use std::sync::Arc;

use derive_getters::Getters;
use miette::{NamedSource, SourceSpan};

#[derive(Debug, Clone, Getters)]
pub struct Place {
    source: NamedSource<Arc<str>>,
    span: SourceSpan,
}

impl Place {
    #[must_use]
    pub fn new(source: NamedSource<Arc<str>>, span: SourceSpan) -> Self {
        Self { source, span }
    }
}
