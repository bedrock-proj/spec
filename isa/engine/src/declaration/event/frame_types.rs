use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::layout::layout_field::LayoutField;

use crate::declaration::event::frame_type::FrameType;
use crate::declaration::record::layout_slot::Kind as SlotKind;

/// The frame types and the frame field that their codes go into.
#[declaration]
pub struct FrameTypes {
    #[yaml(key = "field")]
    field: LayoutField<SlotKind>,
    #[yaml(key = "frame_types", item = "frame_type.yaml")]
    frame_types: DirectoryCollection<FrameType>,
}
