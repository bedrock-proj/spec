use derive_visitor::Drive;

use crate::augment::declared::Declared;

#[derive(Debug, Drive)]
pub enum Part<Item: Declared> {
    Text(#[drive(skip)] String),
    Placeholder(Item),
}
