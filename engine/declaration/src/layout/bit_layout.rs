use bedrock_declaration::declaration;

use crate::augment::nothing::Nothing;
use crate::collection::List as ListCollection;
use crate::layout::layout_field::LayoutField;
use crate::value::bit_pattern::BitPattern;

#[declaration]
pub struct BitLayout<Kind = Nothing> {
    #[yaml(key = "pattern")]
    pattern: BitPattern,
    #[yaml(key = "fields")]
    fields: ListCollection<LayoutField<Kind>>,
}
