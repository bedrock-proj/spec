use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::reference::fill::Fill;

use crate::abi::holds::Holds;
use crate::abi::sees::Sees;
use crate::failure::Failure;
use crate::failure::kind::Kind;
use crate::reference::resolver::target_path;
use crate::tree::placed::Placed;

/// Pass 2's walker for an ABI: it fills each reference it is handed by path or by a name under a
/// base, from the `Paths` of its target type that `tree` sees, its own or a tree's below it, and
/// collects a failure at the reference's place for each that it cannot fill (0046). It checks no
/// scope: an ABI sees every module (0043).
pub struct Resolver<'a, Tree: ?Sized> {
    tree: &'a Tree,
    failures: &'a mut Failures<Failure>,
}

impl<'a, Tree: ?Sized> Resolver<'a, Tree> {
    #[must_use]
    pub fn of(tree: &'a Tree, failures: &'a mut Failures<Failure>) -> Self {
        Self { tree, failures }
    }
}

impl<Target, Tree> Fill<Target> for Resolver<'_, Tree>
where
    Target: ?Sized + 'static,
    Tree: Sees<Target> + Holds + ?Sized,
    Tree::Found: Placed,
{
    fn fill(&mut self, reference: &Reference<Target>) {
        let Some(path) = target_path::<Tree::Found>(reference.path()) else {
            return;
        };
        let kind = match Sees::<Target>::paths(self.tree).find(&path) {
            Some(id) => return reference.fill(id),
            None if self.tree.holds(&path) => Kind::WrongKind,
            None => Kind::NoTarget,
        };
        self.failures
            .push(Failure::new(kind, Some(reference.place().clone())));
    }
}
