use bedrock_declaration::declaration;
use bedrock_declaration::set::Set;

use crate::declaration::relocation::Relocation;

#[declaration]
#[yaml(file = "code_model.yaml")]
pub struct CodeModel {
    #[yaml(key = "relocations")]
    relocations: Set<Relocation>,
}
