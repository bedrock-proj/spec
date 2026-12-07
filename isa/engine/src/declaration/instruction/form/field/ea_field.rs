use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;

use crate::declaration::ea::profile::Profile;
use crate::declaration::ea::profile::form::Form as EaForm;
use crate::declaration::instruction::operand::Operand;
use crate::declaration::instruction::operand::width::Width;

#[declaration]
pub struct EaField {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "profile")]
    profile: Profile,
    #[yaml(key = "width")]
    width: Option<Reference<dyn Width>>,
    #[yaml(key = "excluded", base = profile)]
    excluded: Option<Set<EaForm>>,
}
