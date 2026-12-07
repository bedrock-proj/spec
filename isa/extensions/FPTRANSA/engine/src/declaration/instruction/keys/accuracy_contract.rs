pub mod anchor;
pub mod property;

use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::instruction::keys::accuracy_contract::anchor::Anchor;
use crate::declaration::instruction::keys::accuracy_contract::property::Property;

#[declaration]
pub struct AccuracyContract {
    #[yaml(key = "contract_id")]
    contract_id: Integer,
    #[yaml(key = "reference")]
    reference: LatexText,
    #[yaml(key = "domain")]
    domain: LatexText,
    #[yaml(key = "special_values")]
    special_values: OrderedList<LatexText>,
    #[yaml(key = "anchors")]
    anchors: OrderedList<Anchor>,
    #[yaml(key = "properties")]
    properties: OrderedList<Property>,
    #[yaml(key = "notes")]
    notes: Option<OrderedList<LatexText>>,
}
