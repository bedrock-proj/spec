pub mod event;
pub mod events;

use bedrock_declaration::declaration;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::event::class::events::Events;
use crate::declaration::event::frame_type::FrameType;

#[declaration]
#[yaml(file = "class.yaml")]
pub struct Class {
    #[yaml(key = "value")]
    number: FieldValue,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "frame_type")]
    frame_type: Option<FrameType>,
    #[child(part = "event")]
    events: Option<Events>,
}
