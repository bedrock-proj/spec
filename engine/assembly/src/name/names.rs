use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::failure::place::Place;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::reference::fill::Fill;
use bedrock_declaration::reference::path::Path as ReferencePath;

use crate::failure::Failure;
use crate::failure::kind::Kind;
use crate::reference::scope::Scope;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;
use crate::tree::node_path::NodePath;
use crate::tree::placed::Placed;
use crate::tree::target_paths::TargetPaths;

/// A walk's resolver for the names with no base a node holds: each is the child or member of
/// `holder` the node names, found in the `Paths` of the name's target type and seen from `scope`
/// (0090). A name already filled is passed over, and so is one the `Paths` of its type does not
/// hold under `holder`: another holder of the node, or the check that every reference is filled,
/// takes it.
pub struct Names<'a, 'd> {
    assembled: &'a Assembled<'d>,
    scope: &'a Scope,
    holder: &'a NodePath,
    failures: &'a mut Failures<Failure>,
}

impl<'a, 'd> Names<'a, 'd> {
    #[must_use]
    pub fn of(
        assembled: &'a Assembled<'d>,
        scope: &'a Scope,
        holder: &'a NodePath,
        failures: &'a mut Failures<Failure>,
    ) -> Self {
        Self {
            assembled,
            scope,
            holder,
            failures,
        }
    }

    /// `derive_getters` would borrow `self` for this, which a walk that rebases these names
    /// cannot give.
    #[must_use]
    pub fn assembled(&self) -> &'a Assembled<'d> {
        self.assembled
    }

    /// Fails with `kind` at `place`, among the failures of the names.
    pub fn fail(&mut self, kind: Kind, place: &Place) {
        self.failures.push(Failure::new(kind, Some(place.clone())));
    }

    /// These names, found under `holder` instead.
    #[must_use]
    pub fn rebased<'b>(&'b mut self, holder: &'b NodePath) -> Names<'b, 'd> {
        Names {
            assembled: self.assembled,
            scope: self.scope,
            holder,
            failures: self.failures,
        }
    }
}

impl<'d, Target> Fill<Target> for Names<'_, 'd>
where
    Target: ?Sized + 'static,
    TargetPaths<'d>: Lookup<Target>,
    <TargetPaths<'d> as Lookup<Target>>::Found: Placed,
{
    fn fill(&mut self, reference: &Reference<Target>) {
        let ReferencePath::Name { base: None, name } = reference.path() else {
            return;
        };
        if reference.target().is_some() {
            return;
        }
        let path = <TargetPaths<'d> as Lookup<Target>>::Found::placed(self.holder, name);
        let paths = self.assembled.target_paths();
        let Some(id) = Lookup::<Target>::paths(paths).find(&path) else {
            return;
        };
        if paths
            .every_path()
            .get(&path)
            .is_some_and(|&module| self.scope.sees(module))
        {
            reference.fill(id);
        } else {
            self.failures.push(Failure::new(
                Kind::OutOfScope,
                Some(reference.place().clone()),
            ));
        }
    }
}
