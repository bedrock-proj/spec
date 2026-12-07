pub mod property;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;
use bedrock_isa::declaration::size::Size;

use crate::declaration::properties::property::Property;

#[declaration]
pub struct Properties {
    #[yaml(key = "data")]
    data: Size,
    #[yaml(key = "properties")]
    properties: ListCollection<Property>,
}
