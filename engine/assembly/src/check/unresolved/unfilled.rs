use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::reference::fill::Fill;

use crate::failure::Failure;
use crate::failure::kind::Kind;

/// A walk's resolver that fills nothing: it collects a failure at the place of each reference
/// with no target, a name that neither pass 2 nor its node resolved (0090).
pub struct Unfilled<'a> {
    failures: &'a mut Failures<Failure>,
}

impl<'a> Unfilled<'a> {
    #[must_use]
    pub fn of(failures: &'a mut Failures<Failure>) -> Self {
        Self { failures }
    }
}

impl<Target: ?Sized + 'static> Fill<Target> for Unfilled<'_> {
    fn fill(&mut self, reference: &Reference<Target>) {
        if reference.target().is_none() {
            self.failures.push(Failure::new(
                Kind::Unresolved,
                Some(reference.place().clone()),
            ));
        }
    }
}
