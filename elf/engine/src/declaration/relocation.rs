pub mod bits;
pub mod overflow;
pub mod place;

use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::value::boolean::Boolean;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::name::Name;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::relocation::bits::Bits;
use crate::declaration::relocation::overflow::Overflow;
use crate::declaration::relocation::place::Place;

#[declaration]
#[yaml(file = "relocation.yaml")]
pub struct Relocation {
    #[yaml(key = "number")]
    number: Integer,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "calculation")]
    calculation: LatexText,
    #[yaml(key = "bits")]
    bits: Bits,
    #[yaml(key = "signed")]
    signed: Option<Boolean>,
    #[yaml(key = "overflow")]
    overflow: Option<Overflow>,
    #[yaml(key = "notation")]
    notation: Option<Name>,
    #[yaml(key = "places")]
    places: Option<OrderedList<Place>>,
}
