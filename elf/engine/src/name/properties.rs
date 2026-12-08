//! The properties' names: a property's `bits_of`, a property of the same file (0090).

use bedrock_declaration::reference::references::References;

use crate::name::names::Names;
use crate::node::properties::Properties;
use crate::tree::assembled::Assembled;

impl<'e> Properties<'e> {
    /// Fills each name with no base the properties hold, as a member of this node:
    /// `bits_of: GNU_PROPERTY_BEDROCK_ISA_1_NEEDED` is `elf/properties#GNU_PROPERTY_BEDROCK_ISA_1_NEEDED`.
    pub fn resolve_names(&self, assembled: &Assembled<'_, '_, 'e>) {
        self.declaration()
            .resolve_references(&mut Names::of(assembled, self.path()));
    }
}
