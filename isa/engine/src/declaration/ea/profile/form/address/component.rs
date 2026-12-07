use crate::declaration::ea::profile::form::field::Field;
use crate::declaration::register::Register;
use bedrock_declaration::declaration;

#[declaration]
pub struct Component {
    #[yaml(key = "field")]
    field: Option<Field>,
    #[yaml(key = "register")]
    register: Option<Register>,
    #[yaml(key = "update")]
    update: Option<Update>,
}

#[declaration]
pub enum Update {
    #[yaml(word = "post_inc")]
    PostInc,
    #[yaml(word = "pre_dec")]
    PreDec,
}
