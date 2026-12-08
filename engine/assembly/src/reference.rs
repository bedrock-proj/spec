//! Pass 2: fills each reference by path, and each name under a base, in one walk of the base's
//! declaration and one of each addition (0046, 0090).

pub mod resolver;
pub mod scope;

use bedrock_declaration::building::segments::Segments;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reference::path::Path as ReferencePath;

use crate::failure::Failure;
use crate::reference::resolver::Resolver;
use crate::reference::scope::Scope;
use crate::tree::assembled::Assembled;

impl Assembled<'_> {
    /// Fills every reference by path, full or relative, and every name under a base, each seen
    /// from the module whose declaration holds it (0043): the base's declaration, with the
    /// extension list's items, is the base's, and an addition is its extension's, numbered by its
    /// place in the module order. The base's declaration is walked once and each addition once, so
    /// a template register's references are filled once. A name with no base is left to the node
    /// that holds it (0090).
    ///
    /// # Errors
    /// Every reference that finds nothing, finds a node or member of another kind, or finds one
    /// its module does not see, at the reference's place.
    pub(crate) fn resolve(&self) -> Result<(), Failures<Failure>> {
        let mut failures = Failures::default();
        for (module, declaration) in self.module_declarations() {
            declaration.resolve_references(&mut Resolver::of(
                self,
                Scope::of(module, self),
                &mut failures,
            ));
        }
        failures.into_result()
    }
}

/// The path a reference path names, as path parts: a relative one below its base (0061). A name
/// is no path, and names nothing here.
pub(crate) fn segments(path: &ReferencePath) -> Option<Segments<'_>> {
    match path {
        ReferencePath::Absolute(text) => Some(Segments::root(text)),
        ReferencePath::Relative { base, path } => segments(base).map(|base| base.joined(path)),
        ReferencePath::Name { .. } => None,
    }
}
