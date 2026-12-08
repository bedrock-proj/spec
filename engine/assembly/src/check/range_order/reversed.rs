use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::failure::place::Place;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::reference::fill::Fill;

use crate::failure::Failure;
use crate::failure::kind::Kind;

/// A walk's resolver that fills nothing: it collects a failure at the place of each range whose
/// filled start comes after its filled end (D24). The ends of one range name the same type, and
/// each type's `Paths` holds what a range runs over in its order: a group's registers as the group
/// lists them, base items first and then each module's in module order; a table's entries as the
/// table lists them; a record's expanded slots in record order. So the order is the order of the
/// ends' `Id`s.
pub struct Reversed<'a> {
    failures: &'a mut Failures<Failure>,
}

impl<'a> Reversed<'a> {
    #[must_use]
    pub fn of(failures: &'a mut Failures<Failure>) -> Self {
        Self { failures }
    }
}

impl<Target: ?Sized + 'static> Fill<Target> for Reversed<'_> {
    fn fill(&mut self, _reference: &Reference<Target>) {}

    fn fill_range(&mut self, place: &Place, start: &Reference<Target>, end: &Reference<Target>) {
        if let (Some(start), Some(end)) = (start.target(), end.target())
            && start.index() > end.index()
        {
            self.failures
                .push(Failure::new(Kind::RangeOrder, Some(place.clone())));
        }
    }
}
