use bedrock_declaration::declaration;
use bedrock_declaration::value::letter::Letter;

#[declaration(referable)]
pub struct Field {
    #[yaml(key = "letter")]
    letter: Letter,
    #[yaml(key = "kind")]
    kind: Kind,
}

#[declaration]
pub enum Kind {
    #[yaml(word = "index")]
    Index,
    #[yaml(word = "offset")]
    Offset,
    #[yaml(word = "sign")]
    Sign,
}
