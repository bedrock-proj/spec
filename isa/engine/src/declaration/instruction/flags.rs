pub mod read;

use bedrock_declaration::declaration;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::map::Map;

use crate::declaration::instruction::flags::read::Read;

#[declaration]
pub struct Flags {
    #[yaml(key = "read")]
    read: Option<Read>,
    #[yaml(key = "write")]
    write: Option<Map<LayoutField, Write>>,
}

#[declaration]
pub enum Write {
    #[yaml(word = "computed")]
    Computed,
    #[yaml(word = "copied")]
    Copied,
    #[yaml(word = "zero")]
    Zero,
}
