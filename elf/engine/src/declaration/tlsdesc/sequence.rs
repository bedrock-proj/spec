pub mod call;

use bedrock_declaration::declaration;
use bedrock_declaration::value::text::Assembly;

use crate::declaration::tlsdesc::sequence::call::Call;

#[declaration]
pub struct Sequence {
    #[yaml(key = "descriptor")]
    descriptor: Assembly,
    #[yaml(key = "call")]
    call: Call,
    #[yaml(key = "relaxed")]
    relaxed: Assembly,
}
