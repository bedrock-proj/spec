pub mod class;

use bedrock_declaration::collection::Map as MapCollection;
use bedrock_declaration::declaration;
use bedrock_isa::declaration::register::Register;

use crate::declaration::registers::r#return::class::Class;

#[declaration]
pub struct Return {
    #[yaml(key = "sret_address")]
    sret_address: Register,
    #[yaml(key = "classes")]
    classes: MapCollection<Class>,
}
