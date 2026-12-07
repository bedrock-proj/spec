#[declaration]
pub enum Kind {
    #[yaml(word = "escape")]
    Escape,
    #[yaml(word = "immediate")]
    Immediate,
    #[yaml(word = "memory")]
    Memory,
}
use bedrock_declaration::declaration;
