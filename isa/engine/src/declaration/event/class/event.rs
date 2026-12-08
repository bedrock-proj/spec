use bedrock_declaration::declaration;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::event::error_code::ErrorCode;
use crate::declaration::event::frame_type::FrameType;

#[declaration(referable)]
pub struct Event {
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "selector")]
    selector: FieldValue,
    #[yaml(key = "frame_type")]
    frame_type: FrameType,
    #[yaml(key = "saved_pc")]
    saved_pc: SavedPc,
    #[yaml(key = "error_code")]
    #[child(file = "error_code.yaml", part = "error_code")]
    error_code: Option<ErrorCode>,
}

#[declaration]
pub enum SavedPc {
    #[yaml(word = "current")]
    Current,
    #[yaml(word = "failed")]
    Failed,
    #[yaml(word = "next")]
    Next,
}
