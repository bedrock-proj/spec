use bedrock_declaration::declaration;

#[declaration(referable)]
pub struct Range<Item> {
    #[yaml(key = "start")]
    start: Item,
    #[yaml(key = "end")]
    end: Option<Item>,
}
