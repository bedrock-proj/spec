pub mod field;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::value::bit_pattern::BitPattern;

use crate::declaration::memory::page_table::linear_address::field::Field;

#[declaration]
pub struct LinearAddress {
    #[yaml(key = "pattern")]
    pattern: BitPattern,
    #[members]
    #[yaml(key = "fields")]
    fields: ListCollection<Field>,
}
