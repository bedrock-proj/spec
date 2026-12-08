use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::layout::layout_field::LayoutField;

use crate::declaration::cpuid::class::leaf::Leaf;

/// The leaves of a CPUID class and the field of the query selector that their numbers go into.
#[declaration]
pub struct Leaves {
    #[yaml(key = "field")]
    field: LayoutField,
    #[yaml(key = "leaves", item = "leaf.yaml")]
    leaves: DirectoryCollection<Leaf>,
}
