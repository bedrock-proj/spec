use bedrock_declaration::declaration;

#[declaration]
pub enum Overflow {
    #[yaml(word = "check")]
    Check,
    #[yaml(word = "wrap")]
    Wrap,
}
