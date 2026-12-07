pub mod leaf;

use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::cpuid::class::leaf::Leaf;

#[declaration]
#[yaml(file = "class.yaml")]
pub struct Class {
    #[yaml(key = "value")]
    number: Integer,
    #[yaml(key = "description")]
    description: LatexText,
    #[child(list = "leaf.yaml")]
    leaves: DirectoryCollection<Leaf>,
}
