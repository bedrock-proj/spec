pub mod register_field;
pub mod table_field;

use crate::declaration::ea::profile::form::field::register_field::RegisterField;
use crate::declaration::ea::profile::form::field::table_field::TableField;
use bedrock_declaration::declaration;

#[declaration(referable)]
#[yaml(tag = "kind")]
pub enum Field {
    #[yaml(word = "register")]
    Register(RegisterField),
    #[yaml(word = "table")]
    Table(TableField),
}
