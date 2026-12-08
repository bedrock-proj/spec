use bedrock_declaration::declaration;
use bedrock_declaration::set::Set;

use crate::declaration::relocation::Relocation;

#[declaration]
pub struct CodeModel {
    #[yaml(key = "relocations")]
    relocations: Set<Relocation>,
}
