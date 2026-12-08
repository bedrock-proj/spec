use crate::failure::place::Place;

/// A declaration and the place it was read at: the YAML node it was read from (0091). A
/// declaration with no file of its own read no YAML and is not located.
pub trait Located {
    fn place(&self) -> &Place;
}

/// A boxed declaration is where its value is.
impl<Item: Located + ?Sized> Located for Box<Item> {
    fn place(&self) -> &Place {
        (**self).place()
    }
}
