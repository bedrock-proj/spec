//! The check that every reference is filled (0090).

pub mod unfilled;

use bedrock_declaration::failure::failures::Failures;

use crate::check::unresolved::unfilled::Unfilled;
use crate::failure::Failure;
use crate::tree::assembled::Assembled;

impl Assembled<'_> {
    /// Fails each reference with no target, at its place: a name its node did not resolve. The
    /// base's declaration and each addition are walked once, as pass 2 walks them.
    ///
    /// # Errors
    /// [`Kind::Unresolved`](crate::failure::kind::Kind::Unresolved) at each reference with no
    /// target.
    pub(crate) fn check_unresolved(&self) -> Result<(), Failures<Failure>> {
        let mut failures = Failures::default();
        for (_, declaration) in self.module_declarations() {
            declaration.resolve_references(&mut Unfilled::of(&mut failures));
        }
        failures.into_result()
    }
}
