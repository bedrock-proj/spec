pub mod width;

use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::instruction::operand::width::Width;
use crate::declaration::register::group::Group;

#[declaration(referable)]
pub struct Operand {
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "role")]
    role: Role,
    #[yaml(key = "group")]
    group: Option<Group>,
    #[yaml(key = "width")]
    width: Option<Reference<dyn Width>>,
}

#[declaration]
pub enum Role {
    #[yaml(word = "address")]
    Address,
    #[yaml(word = "control_target")]
    ControlTarget,
    #[yaml(word = "size")]
    Size,
    #[yaml(word = "value")]
    Value,
}
