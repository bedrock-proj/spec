use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::record::described_slot::DescribedSlot;

#[declaration]
#[yaml(file = "frame_type.yaml")]
pub struct FrameType {
    #[yaml(key = "code")]
    code: Integer,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "payload_slots")]
    payload_slots: Option<OrderedList<DescribedSlot>>,
}
