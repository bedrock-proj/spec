use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;

#[declaration]
pub enum Bits {
    Value(Integer),
    #[yaml(word = "uleb128")]
    Uleb128,
    #[yaml(word = "variable")]
    Variable,
}
