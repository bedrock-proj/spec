use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::layout::layout_field::LayoutField;

use crate::declaration::cpuid::class::leaf::index::Index;

/// The indices of a CPUID leaf and the field of the query selector that their numbers go into.
#[declaration]
pub struct Indices {
    #[yaml(key = "field")]
    field: LayoutField,
    #[yaml(key = "indices", item = "index.yaml")]
    indices: DirectoryCollection<Index>,
}
