use bedrock_assembly::abi::holds::Holds;
use bedrock_assembly::abi::sees::Sees;
use bedrock_assembly::failure::Failure;
use bedrock_assembly::tree::paths::Paths;
use bedrock_assembly::tree::tree::Tree as IsaTree;
use bedrock_declaration::building::segments::Segments;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reference::id::Id;
use bedrock_declaration::reference::resolve::Resolve;
use derive_getters::Getters;

use crate::declaration::root::Root;
use crate::name::resolve_names;
use crate::tree::assembled::Assembled;

/// The ELF ABI's tree on top of the ISA tree, with every ELF reference filled (0049): the ISA
/// tree it is given is not changed.
#[derive(Getters)]
pub struct Tree<'t, 'd, 'e> {
    assembled: Assembled<'t, 'd, 'e>,
}

impl<'t, 'd, 'e> Tree<'t, 'd, 'e> {
    /// Empties every reference the `elf` root holds (0046), builds its nodes (pass 1), fills each
    /// reference by path and each name under a base, into the ISA tree or the ELF ABI (pass 2),
    /// checks that each range pass 2 filled runs forward, lets the properties node resolve
    /// `bits_of` (0090), and checks that every reference is filled. The ELF ABI sees every module
    /// (0043). Each stage collects all its failures, and one that fails stops the next.
    ///
    /// `root` is borrowed as `&'e mut`, its own lifetime, so two trees are never built from it at
    /// once, and a tree can be dropped and built again from it while the ISA tree lives (0046):
    ///
    /// ```compile_fail,E0499
    /// use bedrock_assembly::tree::tree::Tree as IsaTree;
    /// use bedrock_elf::declaration::root::Root;
    /// use bedrock_elf::tree::tree::Tree;
    /// fn two_trees(isa: &IsaTree<'_>, root: &mut Root) {
    ///     let first = Tree::of(isa, root);
    ///     let second = Tree::of(isa, root);
    ///     drop((first, second));
    /// }
    /// ```
    ///
    /// # Errors
    /// The failures of the first stage that fails.
    pub fn of(isa: &'t IsaTree<'d>, root: &'e mut Root) -> Result<Self, Failures<Failure>> {
        Assembled::of(isa, root, &Segments::root("elf"), resolve_names)
            .map(|assembled| Self { assembled })
    }
}

/// What an `Id` finds: what the `Paths` of its target type, the ISA tree's or the ELF ABI's,
/// holds at its index (0089).
impl<'t, 'd, 'e, Target: ?Sized + 'static> Resolve<Target> for Tree<'t, 'd, 'e>
where
    Assembled<'t, 'd, 'e>: Sees<Target>,
{
    type Found = <Assembled<'t, 'd, 'e> as Sees<Target>>::Found;

    fn found(&self, id: Id<Target>) -> &Self::Found {
        Sees::<Target>::paths(&self.assembled).found(id)
    }
}

/// What the C ABI tree built on this tree sees of it: the `Paths` of each ISA and ELF target type
/// (0049).
impl<'t, 'd, 'e, Target: ?Sized> Sees<Target> for Tree<'t, 'd, 'e>
where
    Assembled<'t, 'd, 'e>: Sees<Target>,
{
    type Found = <Assembled<'t, 'd, 'e> as Sees<Target>>::Found;

    fn paths(&self) -> &Paths<Target, Self::Found> {
        Sees::<Target>::paths(&self.assembled)
    }
}

/// A node or member of any type is held at a path the ISA tree or the ELF ABI has.
impl Holds for Tree<'_, '_, '_> {
    fn holds(&self, path: &str) -> bool {
        self.assembled.holds(path)
    }
}
