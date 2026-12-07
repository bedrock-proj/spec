use bedrock_declaration::declaration;
use bedrock_declaration::value::text::Assembly;

#[declaration]
pub struct Relaxation {
    #[yaml(key = "original")]
    original: Assembly,
    #[yaml(key = "relaxed")]
    relaxed: Assembly,
}
