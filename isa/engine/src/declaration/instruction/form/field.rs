pub mod control_register_field;
pub mod displacement_field;
pub mod ea_field;
pub mod immediate_field;
pub mod register_field;
pub mod register_pair_field;
pub mod table_field;

use crate::declaration::instruction::form::field::control_register_field::ControlRegisterField;
use crate::declaration::instruction::form::field::displacement_field::DisplacementField;
use crate::declaration::instruction::form::field::ea_field::EaField;
use crate::declaration::instruction::form::field::immediate_field::ImmediateField;
use crate::declaration::instruction::form::field::register_field::RegisterField;
use crate::declaration::instruction::form::field::register_pair_field::RegisterPairField;
use crate::declaration::instruction::form::field::table_field::TableField;
use bedrock_declaration::declaration;

#[declaration]
#[yaml(tag = "kind")]
pub enum Field {
    #[yaml(word = "control_register")]
    ControlRegister(ControlRegisterField),
    #[yaml(word = "displacement")]
    Displacement(DisplacementField),
    #[yaml(word = "ea")]
    Ea(EaField),
    #[yaml(word = "immediate")]
    Immediate(ImmediateField),
    #[yaml(word = "register")]
    Register(RegisterField),
    #[yaml(word = "register_pair")]
    RegisterPair(RegisterPairField),
    #[yaml(word = "table")]
    Table(TableField),
}
