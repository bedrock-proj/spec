use bedrock_declaration::declaration;

use crate::augment::nothing::Nothing;
use crate::collection::List as ListCollection;
use crate::layout::layout_field::LayoutField;
use crate::value::bit_pattern::BitPattern;

/// A layout is handed to the builder that meets it, which keeps it at the path it is walked at
/// and joins to it each later module's layout or layout addition walked at that path (0048, 0092).
#[declaration(joined)]
pub struct BitLayout<Kind = Nothing> {
    #[yaml(key = "pattern")]
    pattern: BitPattern,
    #[members]
    #[yaml(key = "fields")]
    fields: ListCollection<LayoutField<Kind>>,
}
