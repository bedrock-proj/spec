use crate::reference::Reference;
use crate::reference::fill::Fill;
use crate::reference::references::References;

/// A walk's resolver that empties each reference it is handed, so that a tree is built again from
/// the empty state (0046). It is made only by [`Emptier::empty`], which takes the declaration as
/// `&mut`: nothing outside this crate empties a reference through a shared borrow, so no
/// reference a living tree filled is emptied under it.
///
/// A range's two ends are walked as references before the range is handed over (`Set`), so
/// `fill` reaches both and `fill_range` needs nothing more.
pub struct Emptier {
    _private: (),
}

impl Emptier {
    /// Empties every reference `declaration` holds: every one the walk of pass 2 reaches.
    pub fn empty<Declaration: References<Self> + ?Sized>(declaration: &mut Declaration) {
        declaration.resolve_references(&mut Self { _private: () });
    }
}

impl<Target: ?Sized + 'static> Fill<Target> for Emptier {
    fn fill(&mut self, reference: &Reference<Target>) {
        reference.empty();
    }
}
