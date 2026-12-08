pub mod any_field;
pub mod any_table;
pub mod entry;
pub mod field;

use bedrock_declaration::declaration;

use crate::collection::List as ListCollection;
use crate::table::field::Field;

#[declaration]
pub struct Table<Item> {
    #[members]
    #[yaml(key = "fields")]
    fields: ListCollection<Field<Item>>,
    #[members]
    #[yaml(key = "table")]
    table: ListCollection<Item>,
}
