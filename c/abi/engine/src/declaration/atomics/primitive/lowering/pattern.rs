use bedrock_declaration::declaration;

#[declaration]
pub enum Pattern {
    #[yaml(word = "cas_loop")]
    CasLoop,
    #[yaml(word = "ordered_access")]
    OrderedAccess,
}
