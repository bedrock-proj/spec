use bedrock_declaration::declaration;

#[declaration]
pub struct Range<Item> {
    #[yaml(key = "start")]
    start: Item,
    #[yaml(key = "end")]
    end: Option<Item>,
}
