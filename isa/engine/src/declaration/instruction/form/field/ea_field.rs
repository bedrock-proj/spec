use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;

use crate::declaration::ea::profile::any_profile::AnyProfile;
use crate::declaration::ea::profile::form::any_form::AnyForm;
use crate::declaration::instruction::operand::Operand;
use crate::declaration::instruction::operand::width::Width;

#[declaration]
pub struct EaField {
    #[yaml(key = "operand")]
    operand: Operand,
    #[yaml(key = "profile")]
    profile: Reference<dyn AnyProfile>,
    #[yaml(key = "width")]
    width: Option<Reference<dyn Width>>,
    #[yaml(key = "excluded", base = profile)]
    excluded: Option<Set<Reference<dyn AnyForm>>>,
}
