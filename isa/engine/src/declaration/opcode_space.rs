pub mod events;
pub mod space;

use bedrock_declaration::collection::Map as MapCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;

use crate::declaration::opcode_space::events::Events;
use crate::declaration::opcode_space::space::Space;

#[declaration]
#[yaml(file = "opcode_space.yaml")]
pub struct OpcodeSpace {
    #[yaml(key = "events")]
    events: Events,
    #[yaml(key = "class_bits")]
    class_bits: Integer,
    #[yaml(key = "spaces")]
    spaces: MapCollection<Space>,
}
