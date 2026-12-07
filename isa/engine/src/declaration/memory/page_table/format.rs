use bedrock_declaration::declaration;
use bedrock_declaration::layout::enumerated_value::EnumeratedValue;

use crate::declaration::memory::page_table::linear_address::field::Field;

#[declaration]
pub struct Format {
    #[yaml(key = "selector")]
    selector: EnumeratedValue,
    #[yaml(key = "root_level")]
    root_level: Field,
}
