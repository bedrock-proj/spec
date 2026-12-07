pub mod presence_field;
pub mod value_field;

use bedrock_declaration::declaration;
use bedrock_declaration::layout::bit_layout::BitLayout;
use bedrock_declaration::value::name::Name;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::record::layout_slot::presence_field::PresenceField;
use crate::declaration::record::layout_slot::value_field::ValueField;

#[declaration]
pub struct LayoutSlot {
    #[yaml(key = "name")]
    name: Name,
    #[yaml(key = "description")]
    description: Option<LatexText>,
    #[yaml(key = "layout")]
    layout: BitLayout<Kind>,
}

#[declaration]
#[yaml(tag = "kind")]
pub enum Kind {
    #[yaml(word = "event_code")]
    EventCode,
    #[yaml(word = "frame_size")]
    FrameSize,
    #[yaml(word = "frame_type")]
    FrameType,
    #[yaml(word = "presence")]
    Presence(PresenceField),
    #[yaml(word = "value")]
    Value(ValueField),
}
