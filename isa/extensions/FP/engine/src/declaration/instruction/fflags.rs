use bedrock_declaration::declaration;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::map::Map;
use bedrock_declaration::set::Set;

#[declaration]
pub struct Fflags {
    #[yaml(key = "read")]
    read: Option<Set<LayoutField>>,
    #[yaml(key = "write")]
    write: Option<Map<LayoutField, Write>>,
}

#[declaration]
pub enum Write {
    #[yaml(word = "accrued")]
    Accrued,
    #[yaml(word = "computed")]
    Computed,
    #[yaml(word = "copied")]
    Copied,
}
