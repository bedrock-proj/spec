pub mod primitive;
pub mod rmw;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;

use crate::declaration::atomics::primitive::Primitive;
use crate::declaration::atomics::rmw::Rmw;

#[declaration]
pub struct Atomics {
    #[yaml(key = "primitives")]
    primitives: ListCollection<Primitive>,
    #[yaml(key = "rmw")]
    rmw: ListCollection<Rmw>,
}
