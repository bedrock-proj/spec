pub mod any_field;
pub mod entry;
pub mod field;

use bedrock_declaration::declaration;

use crate::collection::List as ListCollection;
use crate::table::field::Field;

#[declaration]
pub struct Table<Item> {
    #[yaml(key = "fields")]
    fields: ListCollection<Field<Item>>,
    #[yaml(key = "table")]
    table: ListCollection<Item>,
}
