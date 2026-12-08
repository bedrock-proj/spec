use crate::failure::place::Place;
use crate::reference::Reference;

/// What a resolver does with a reference to a `Target` it is handed: it finds the target and fills
/// the reference (0088). A resolver without it for some `Target` does not compile.
pub trait Fill<Target: ?Sized + 'static> {
    fn fill(&mut self, reference: &Reference<Target>);

    /// What a resolver does with a range of references written at `place`, once its two ends are
    /// walked: nothing, unless it checks ranges (D24).
    fn fill_range(&mut self, _place: &Place, _start: &Reference<Target>, _end: &Reference<Target>) {
    }
}
