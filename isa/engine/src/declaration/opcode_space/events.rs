use crate::declaration::event::class::event::Event;
use bedrock_declaration::declaration;

#[declaration]
pub struct Events {
    #[yaml(key = "default")]
    default: Event,
    #[yaml(key = "reserved_value")]
    reserved_value: Event,
    #[yaml(key = "unavailable")]
    unavailable: Event,
    #[yaml(key = "operand_relation")]
    operand_relation: Event,
    #[yaml(key = "truncated")]
    truncated: Event,
}
