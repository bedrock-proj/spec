pub mod index;

use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::cpuid::class::leaf::index::Index;

#[declaration]
#[yaml(file = "leaf.yaml")]
pub struct Leaf {
    #[yaml(key = "leaf")]
    number: Integer,
    #[yaml(key = "description")]
    description: LatexText,
    #[child(list = "index.yaml")]
    indices: Option<DirectoryCollection<Index>>,
}
