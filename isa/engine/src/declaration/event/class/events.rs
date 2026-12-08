use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::layout::layout_field::LayoutField;

use crate::declaration::event::class::event::Event;

/// The events of a class and the field of the event code that their selectors go into.
#[declaration]
pub struct Events {
    #[yaml(key = "field")]
    field: LayoutField,
    #[yaml(key = "events", item = "event.yaml")]
    events: DirectoryCollection<Event>,
}
