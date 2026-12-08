use bedrock_declaration::declaration;

use crate::augment::nothing::Nothing;
use crate::collection::List as ListCollection;
use crate::layout::enumerated_value::EnumeratedValue;
use crate::value::letter::Letter;
use crate::value::text::Latex as LatexText;

#[declaration(referable)]
pub struct LayoutField<Kind = Nothing> {
    #[yaml(key = "letter")]
    letter: Letter,
    #[yaml(key = "description")]
    description: LatexText,
    #[members]
    #[yaml(key = "values")]
    values: Option<ListCollection<EnumeratedValue>>,
    #[yaml(flatten)]
    kind: Option<Kind>,
}
