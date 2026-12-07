use bedrock_declaration::declaration;

#[declaration]
pub enum Operand {
    #[yaml(word = "displacement")]
    Displacement,
    #[yaml(word = "immediate")]
    Immediate,
}
