pub mod descriptor;
pub mod format;
pub mod linear_address;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::collection::Map as MapCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::layout::layout_field::LayoutField;

use crate::declaration::memory::page_table::descriptor::Descriptor;
use crate::declaration::memory::page_table::format::Format;
use crate::declaration::memory::page_table::linear_address::LinearAddress;

#[declaration]
#[yaml(file = "page_table.yaml")]
pub struct PageTable {
    #[yaml(key = "root")]
    root: LayoutField,
    #[yaml(key = "linear_address")]
    linear_address: LinearAddress,
    #[yaml(key = "formats")]
    formats: ListCollection<Format>,
    #[yaml(key = "descriptors")]
    descriptors: MapCollection<Descriptor>,
}
