use crate::building::build::Build;
use crate::building::segments::Segments;

/// A builder that takes an optional child by building it when it is there. A builder that
/// takes every child itself, and so takes `Option<Child>` too, does not implement it.
pub trait SkipsAbsent {}

/// An optional child is built when it is there.
impl<'d, Builder: Build<'d, Child> + SkipsAbsent, Child> Build<'d, Option<Child>> for Builder {
    fn build(&mut self, child: &'d Option<Child>, at: Segments<'d>) {
        if let Some(child) = child {
            self.build(child, at);
        }
    }
}
