use bedrock_declaration::declaration;

#[declaration]
pub enum ControlRegisters {
    #[yaml(word = "selector")]
    Selector,
}
