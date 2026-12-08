//! Each ELF node resolves the names with no base its declaration holds (0090).

pub mod names;
pub mod properties;

use bedrock_assembly::tree::lookup::Lookup;

use crate::declaration::properties::Properties as PropertiesDeclaration;
use crate::tree::assembled::Assembled;

/// Lets each node of `assembled` whose declaration holds names with no base resolve them: the
/// properties node, `bits_of` (0090). A name found nowhere is left to the check that every
/// reference is filled; no scope fails, since the ELF ABI sees every module (0043).
pub(crate) fn resolve_names(assembled: &Assembled<'_, '_, '_>) {
    for properties in Lookup::<PropertiesDeclaration>::paths(assembled.target_paths()).all() {
        properties.resolve_names(assembled);
    }
}
