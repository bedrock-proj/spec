use bedrock_declaration::reference::Reference;
use bedrock_declaration::reference::fill::Fill;
use bedrock_declaration::reference::path::Path as ReferencePath;
use bedrock_isa::declaration::record::{Slot, SlotLiteral};

use crate::name::names::Names;
use crate::node::member::Member;
use crate::tree::lookup::Lookup;
use crate::tree::node_path::NodePath;
use crate::tree::placed::Placed;

/// A walk's resolver for the names of a record's presence fields' `slots`: each is looked up
/// among the slots the record's slots of registers give, `<record>#<register>`, and never names a
/// slot written with a name (0014). The one it finds is filled as [`Names`] fills it, seen from
/// its scope; a name that finds none is left to the check that every reference is filled.
pub struct SlotNames<'a, 'd> {
    names: Names<'a, 'd>,
    record: &'a NodePath,
}

impl<'a, 'd> SlotNames<'a, 'd> {
    #[must_use]
    pub fn of(names: Names<'a, 'd>, record: &'a NodePath) -> Self {
        Self { names, record }
    }
}

impl Fill<Slot> for SlotNames<'_, '_> {
    fn fill(&mut self, reference: &Reference<Slot>) {
        let ReferencePath::Name { base: None, name } = reference.path() else {
            return;
        };
        let paths = Lookup::<Slot>::paths(self.names.assembled().target_paths());
        let expanded = paths
            .find(&Member::<Slot>::placed(self.record, name))
            .is_some_and(|id| {
                matches!(
                    paths.found(id).declaration(),
                    Slot::Literal(SlotLiteral::Registers(_))
                )
            });
        if expanded {
            self.names.fill(reference);
        }
    }
}
