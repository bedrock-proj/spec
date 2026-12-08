use crate::failure::place::Place;
use crate::reading::located::Located;
use crate::value::letter::Letter;

/// A bit of a pattern: a leaf that keeps the place of its character (0091).
#[derive(Debug)]
pub enum Bit {
    Zero(Place),
    One(Place),
    Blank(Place),
    Letter(Letter),
}

impl Located for Bit {
    fn place(&self) -> &Place {
        match self {
            Self::Zero(place) | Self::One(place) | Self::Blank(place) => place,
            Self::Letter(letter) => letter.place(),
        }
    }
}
