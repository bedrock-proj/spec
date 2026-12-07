use bedrock_declaration::declaration;

#[declaration]
pub enum Merge {
    #[yaml(word = "and")]
    And,
    #[yaml(word = "equal")]
    Equal,
    #[yaml(word = "or")]
    Or,
    #[yaml(word = "or_and")]
    OrAnd,
}
