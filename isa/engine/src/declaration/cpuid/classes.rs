use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::layout::layout_field::LayoutField;

use crate::declaration::cpuid::class::Class;

/// The CPUID classes and the field of the query selector that their values go into.
#[declaration]
pub struct Classes {
    #[yaml(key = "field")]
    field: LayoutField,
    #[yaml(key = "classes", item = "class.yaml")]
    classes: DirectoryCollection<Class>,
}
