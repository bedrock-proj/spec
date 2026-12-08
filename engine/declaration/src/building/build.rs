use crate::augment::augmentable::Augmentable;
use crate::building::adds::Adds;
use crate::building::children::Children;
use crate::building::segments::Segments;
use crate::reading::located::Located;

/// What a builder does with a child of type `Child` it is handed, with the child's path.
pub trait Build<'d, Child: ?Sized> {
    fn build(&mut self, child: &'d Child, at: Segments<'d>);

    /// What it does with an addition to the child of type `Child` at `at`: it is told of the
    /// addition and walks what it adds there (0048, 0092). A builder that keeps the additions of
    /// `Child` with what they add to does that too.
    fn build_addition(&mut self, addition: &'d Child::Addition, at: Segments<'d>)
    where
        Child: Augmentable,
        Child::Addition: Children<'d, Self> + Located,
        Self: Adds<'d> + Sized,
    {
        self.add(addition.place(), &at);
        addition.build_children(self, &at);
    }
}
