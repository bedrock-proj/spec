use bedrock_declaration::declaration;
use bedrock_declaration::value::text::Assembly;

use crate::declaration::relocation::Relocation;

#[declaration]
pub struct Call {
    #[yaml(key = "assembly")]
    assembly: Assembly,
    #[yaml(key = "relocation")]
    relocation: Relocation,
}
