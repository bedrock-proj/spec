use crate::augment::nothing::Nothing;
use crate::failure::place::Place;
use crate::reading::located::Located;

/// Two declarations of one type at one path, from two modules, are one declaration (0092): what
/// a later one writes of the values the earlier one writes too is written twice. `#[declaration]`
/// writes it for each record, field by field, and for each enum; a collection, which joins item
/// by item, and a layout, which joins bit by bit, repeat nothing.
pub trait Repeats {
    /// Puts in `found` the place of each value this declaration writes that `earlier` writes
    /// too.
    fn find_repeated<'a>(&'a self, earlier: &Self, found: &mut Vec<&'a Place>);
}

/// Puts in `found` the place of `later`, a value both write: it is written twice.
pub fn find_value<'a>(later: &'a impl Located, found: &mut Vec<&'a Place>) {
    found.push(later.place());
}

/// An optional value is repeated only where both write it.
impl<Item: Repeats> Repeats for Option<Item> {
    fn find_repeated<'a>(&'a self, earlier: &Self, found: &mut Vec<&'a Place>) {
        if let (Some(later), Some(earlier)) = (self, earlier) {
            later.find_repeated(earlier, found);
        }
    }
}

impl<Item: Repeats> Repeats for Box<Item> {
    fn find_repeated<'a>(&'a self, earlier: &Self, found: &mut Vec<&'a Place>) {
        (**self).find_repeated(earlier, found);
    }
}

/// The default of a record's extension keys writes nothing.
impl Repeats for () {
    fn find_repeated<'a>(&'a self, _earlier: &Self, _found: &mut Vec<&'a Place>) {}
}

impl Repeats for Nothing {
    fn find_repeated<'a>(&'a self, _earlier: &Self, _found: &mut Vec<&'a Place>) {
        match *self {}
    }
}
