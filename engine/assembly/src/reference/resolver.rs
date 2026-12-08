use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::reference::fill::Fill;
use bedrock_declaration::reference::id::Id;
use bedrock_declaration::reference::path::Path as ReferencePath;

use crate::failure::Failure;
use crate::failure::kind::Kind;
use crate::reference::scope::Scope;
use crate::reference::segments;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;
use crate::tree::node_path::NodePath;
use crate::tree::placed::Placed;
use crate::tree::target_paths::TargetPaths;

/// Pass 2's walker for the declarations of one module: it fills each reference it is handed by
/// path or by a name under a base, seen from `scope`, and collects a failure at the reference's
/// place for each that it cannot fill (0046).
pub struct Resolver<'a, 'd> {
    assembled: &'a Assembled<'d>,
    scope: Scope,
    failures: &'a mut Failures<Failure>,
}

impl<'a, 'd> Resolver<'a, 'd> {
    #[must_use]
    pub fn of(
        assembled: &'a Assembled<'d>,
        scope: Scope,
        failures: &'a mut Failures<Failure>,
    ) -> Self {
        Self {
            assembled,
            scope,
            failures,
        }
    }

    /// The `Id` of the `Target` at `path`, checked for being there, for its kind, then for its
    /// scope.
    fn find<Target: ?Sized>(&self, path: &str) -> Result<Id<Target>, Kind>
    where
        TargetPaths<'d>: Lookup<Target>,
    {
        let paths = self.assembled.target_paths();
        let module = *paths.every_path().get(path).ok_or(Kind::NoTarget)?;
        let id = Lookup::<Target>::paths(paths)
            .find(path)
            .ok_or(Kind::WrongKind)?;
        if self.scope.sees(module) {
            Ok(id)
        } else {
            Err(Kind::OutOfScope)
        }
    }
}

/// The path a reference names, for a target found as `Found`: a full or relative path's own, and
/// a name under a base the base's node's child or member `name` (0090). The base's node is the
/// base's path without its members. A name with no base gives none. The ABI trees fill their
/// references by the same rule.
#[must_use]
pub fn target_path<Found: Placed>(path: &ReferencePath) -> Option<String> {
    match path {
        ReferencePath::Name {
            base: Some(base),
            name,
        } => segments(base).map(|base| Found::placed(&NodePath::of(&base.holder()), name)),
        ReferencePath::Name { base: None, .. } => None,
        ReferencePath::Absolute(_) | ReferencePath::Relative { .. } => {
            segments(path).map(|at| at.text())
        }
    }
}

impl<'d, Target> Fill<Target> for Resolver<'_, 'd>
where
    Target: ?Sized + 'static,
    TargetPaths<'d>: Lookup<Target>,
    <TargetPaths<'d> as Lookup<Target>>::Found: Placed,
{
    fn fill(&mut self, reference: &Reference<Target>) {
        let Some(path) =
            target_path::<<TargetPaths<'d> as Lookup<Target>>::Found>(reference.path())
        else {
            return;
        };
        match self.find::<Target>(&path) {
            Ok(id) => reference.fill(id),
            Err(kind) => self
                .failures
                .push(Failure::new(kind, Some(reference.place().clone()))),
        }
    }
}
