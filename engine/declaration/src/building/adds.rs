use crate::building::segments::Segments;
use crate::failure::place::Place;

/// A builder told where each collection item read as an addition stands, by the place it was
/// read at, so that it can check, once every module is joined, that a module declares that path
/// (0092).
pub trait Adds<'d> {
    fn add(&mut self, addition: &'d Place, at: &Segments<'d>);
}
