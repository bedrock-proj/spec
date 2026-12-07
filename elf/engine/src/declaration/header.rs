pub mod identification;
pub mod machine;

use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;

use crate::declaration::header::identification::Identification;
use crate::declaration::header::machine::Machine;

#[declaration]
pub struct Header {
    #[yaml(key = "machine")]
    machine: Machine,
    #[yaml(key = "flags")]
    flags: Integer,
    #[yaml(key = "identification")]
    identification: Identification,
}
