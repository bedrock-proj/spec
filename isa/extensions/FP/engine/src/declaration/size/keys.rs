#[declaration]
pub struct Keys {
    #[yaml(key = "format")]
    format: Format,
}

#[declaration]
pub enum Format {
    #[yaml(word = "binary16")]
    Binary16,
    #[yaml(word = "binary32")]
    Binary32,
    #[yaml(word = "binary64")]
    Binary64,
}
use bedrock_declaration::declaration;
