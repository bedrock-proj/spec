pub mod monotonic_property;
pub mod range_property;
pub mod symmetry_property;

use crate::declaration::instruction::keys::accuracy_contract::property::monotonic_property::MonotonicProperty;
use crate::declaration::instruction::keys::accuracy_contract::property::range_property::RangeProperty;
use crate::declaration::instruction::keys::accuracy_contract::property::symmetry_property::SymmetryProperty;
use bedrock_declaration::declaration;

#[declaration]
pub enum Property {
    #[yaml(key = "symmetry")]
    Symmetry(SymmetryProperty),
    #[yaml(key = "monotonic")]
    Monotonic(MonotonicProperty),
    #[yaml(key = "range")]
    Range(RangeProperty),
}
