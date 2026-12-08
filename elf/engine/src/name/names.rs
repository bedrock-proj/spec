use bedrock_assembly::tree::node_path::NodePath;
use bedrock_assembly::tree::placed::Placed;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::reference::fill::Fill;
use bedrock_declaration::reference::path::Path as ReferencePath;

use crate::tree::assembled::Assembled;
use bedrock_assembly::abi::sees::Sees;

/// A walk's resolver for the names with no base an ELF node holds: each is the child or member of
/// `holder` the node names, found in the `Paths` of the name's target type (0090). A name already
/// filled is passed over, and so is one the `Paths` of its type does not hold under `holder`: the
/// check that every reference is filled takes it.
pub struct Names<'a, 't, 'd, 'e> {
    assembled: &'a Assembled<'t, 'd, 'e>,
    holder: &'a NodePath,
}

impl<'a, 't, 'd, 'e> Names<'a, 't, 'd, 'e> {
    #[must_use]
    pub fn of(assembled: &'a Assembled<'t, 'd, 'e>, holder: &'a NodePath) -> Self {
        Self { assembled, holder }
    }
}

impl<'t, 'd, 'e, Target> Fill<Target> for Names<'_, 't, 'd, 'e>
where
    Target: ?Sized + 'static,
    Assembled<'t, 'd, 'e>: Sees<Target>,
    <Assembled<'t, 'd, 'e> as Sees<Target>>::Found: Placed,
{
    fn fill(&mut self, reference: &Reference<Target>) {
        let ReferencePath::Name { base: None, name } = reference.path() else {
            return;
        };
        if reference.target().is_some() {
            return;
        }
        let path = <Assembled<'t, 'd, 'e> as Sees<Target>>::Found::placed(self.holder, name);
        if let Some(id) = self.assembled.find::<Target>(&path) {
            reference.fill(id);
        }
    }
}
