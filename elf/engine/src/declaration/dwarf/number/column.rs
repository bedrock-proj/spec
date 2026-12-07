use bedrock_declaration::declaration;

#[declaration]
pub enum Column {
    #[yaml(word = "event_return_address")]
    EventReturnAddress,
}
