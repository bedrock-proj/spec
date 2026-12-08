use crate::failure::place::Place;
use crate::reference::Reference;
use crate::reference::fill::Fill;
use crate::value::field_value::FieldValue;
use crate::value::integer::Integer;

/// An item a range runs between: what a range of it, written at `place`, hands the resolver once
/// its two ends are walked (0088, D24).
pub trait RangeEnd<Resolver> {
    fn fill_range(start: &Self, end: &Self, place: &Place, resolver: &mut Resolver);
}

/// A range of references is handed to the resolver with both ends.
impl<Resolver: Fill<Target>, Target: ?Sized + 'static> RangeEnd<Resolver> for Reference<Target> {
    fn fill_range(start: &Self, end: &Self, place: &Place, resolver: &mut Resolver) {
        resolver.fill_range(place, start, end);
    }
}

/// A range of numbers names nothing, so it hands nothing.
impl<Resolver> RangeEnd<Resolver> for Integer {
    fn fill_range(_start: &Self, _end: &Self, _place: &Place, _resolver: &mut Resolver) {}
}

/// A range of numbers names nothing, so it hands nothing.
impl<Resolver> RangeEnd<Resolver> for FieldValue {
    fn fill_range(_start: &Self, _end: &Self, _place: &Place, _resolver: &mut Resolver) {}
}
