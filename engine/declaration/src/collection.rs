mod directory;
mod list;
mod map;
mod ordered_list;

pub use directory::Directory;
pub use list::List;
pub use map::Map;
pub use ordered_list::OrderedList;

pub trait Collection {
    type Item;
}
