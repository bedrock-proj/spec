pub mod column;
pub mod control_registers;

use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;
use bedrock_declaration::value::integer::Integer;
use bedrock_isa::declaration::register::Register;

use crate::declaration::dwarf::number::column::Column;
use crate::declaration::dwarf::number::control_registers::ControlRegisters;

#[declaration]
pub struct Number {
    #[yaml(key = "number")]
    number: Integer,
    #[yaml(key = "registers")]
    registers: Option<Set<Reference<Register>>>,
    #[yaml(key = "column")]
    column: Option<Column>,
    #[yaml(key = "control_registers")]
    control_registers: Option<ControlRegisters>,
    #[yaml(key = "vendor_numbers")]
    vendor_numbers: Option<Integer>,
}
