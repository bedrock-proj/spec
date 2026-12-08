pub mod bit;
pub mod merge;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::layout::enumerated_value::EnumeratedValue;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::properties::property::bit::Bit;
use crate::declaration::properties::property::merge::Merge;

#[declaration(referable)]
pub struct Property {
    #[yaml(key = "type")]
    number: Integer,
    #[yaml(key = "merge")]
    merge: Merge,
    #[yaml(key = "description")]
    description: LatexText,
    #[members]
    #[yaml(key = "bits")]
    bits: Option<ListCollection<Bit>>,
    #[yaml(key = "bits_of")]
    bits_of: Option<Reference<Property>>,
    #[yaml(key = "values")]
    values: Option<ListCollection<EnumeratedValue>>,
}
