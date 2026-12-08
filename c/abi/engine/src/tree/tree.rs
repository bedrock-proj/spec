use bedrock_assembly::abi::sees::Sees;
use bedrock_assembly::failure::Failure;
use bedrock_declaration::building::segments::Segments;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reference::id::Id;
use bedrock_declaration::reference::resolve::Resolve;
use bedrock_elf::tree::tree::Tree as ElfTree;
use derive_getters::Getters;

use crate::declaration::root::Root;
use crate::tree::assembled::Assembled;

/// The C ABI's tree on top of the ELF tree, with every C ABI reference filled (0049): the ELF
/// tree it is given, and the ISA tree under that, are not changed.
#[derive(Getters)]
pub struct Tree<'t, 'd, 'e> {
    assembled: Assembled<'t, 'd, 'e>,
}

impl<'t, 'd, 'e> Tree<'t, 'd, 'e> {
    /// Empties every reference the `c/abi` root holds (0046), builds its nodes (pass 1), fills
    /// each reference by path and each name under a base, into the ISA tree, the ELF ABI or the
    /// C ABI (pass 2), checks that each range pass 2 filled runs forward, and checks that every
    /// reference is filled. The C ABI sees every module (0043). It holds no name with no base: a
    /// helper's C type names are under `c/abi/types` (D15), so pass 2 fills them, and one that
    /// names no type fails there. Each stage collects all its failures, and one that fails stops
    /// the next.
    ///
    /// `root` is borrowed as `&'e mut`, its own lifetime, so two trees are never built from it at
    /// once, and a tree can be dropped and built again from it while the trees below live (0046).
    ///
    /// # Errors
    /// The failures of the first stage that fails.
    pub fn of(elf: &'t ElfTree<'t, 'd, 't>, root: &'e mut Root) -> Result<Self, Failures<Failure>> {
        Assembled::of(elf, root, &Segments::root("c/abi"), |_| {})
            .map(|assembled| Self { assembled })
    }
}

/// What an `Id` finds: what the `Paths` of its target type, the ISA tree's, the ELF ABI's or the
/// C ABI's, holds at its index (0089).
impl<'t, 'd, 'e, Target: ?Sized + 'static> Resolve<Target> for Tree<'t, 'd, 'e>
where
    Assembled<'t, 'd, 'e>: Sees<Target>,
{
    type Found = <Assembled<'t, 'd, 'e> as Sees<Target>>::Found;

    fn found(&self, id: Id<Target>) -> &Self::Found {
        Sees::<Target>::paths(&self.assembled).found(id)
    }
}
