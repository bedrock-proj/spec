use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::table::field::Field as TableField;

use crate::declaration::register::Register;

/// The control registers and the fields their encodings give bits to.
#[declaration]
pub struct ControlRegisters {
    #[members]
    #[yaml(key = "fields")]
    fields: ListCollection<TableField<Register>>,
    #[yaml(key = "registers", item = "register.yaml")]
    registers: DirectoryCollection<Register>,
}
