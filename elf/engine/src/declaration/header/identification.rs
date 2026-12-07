pub mod class;
pub mod data;
pub mod os_abi;

use bedrock_declaration::declaration;
use bedrock_declaration::set::Set;

use crate::declaration::header::identification::class::Class;
use crate::declaration::header::identification::data::Data;
use crate::declaration::header::identification::os_abi::OsAbi;

#[declaration]
pub struct Identification {
    #[yaml(key = "EI_CLASS")]
    class: Class,
    #[yaml(key = "EI_DATA")]
    data: Data,
    #[yaml(key = "EI_OSABI")]
    os_abi: Set<OsAbi>,
}
