pub mod property;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_isa::declaration::size::Size;

use crate::declaration::properties::property::Property;

#[declaration]
pub struct Properties {
    #[yaml(key = "data")]
    data: Reference<Size>,
    #[members]
    #[yaml(key = "properties")]
    properties: ListCollection<Property>,
}
