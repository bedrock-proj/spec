pub mod event;

use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::event::class::event::Event;
use crate::declaration::event::frame_type::FrameType;

#[declaration]
#[yaml(file = "class.yaml")]
pub struct Class {
    #[yaml(key = "value")]
    number: Integer,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "frame_type")]
    frame_type: Option<FrameType>,
    #[child(list = "event.yaml")]
    events: Option<DirectoryCollection<Event>>,
}
