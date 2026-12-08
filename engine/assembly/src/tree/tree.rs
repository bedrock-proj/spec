use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reference::emptier::Emptier;
use bedrock_declaration::reference::id::Id;
use bedrock_declaration::reference::resolve::Resolve;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;
use derive_getters::Getters;

use crate::abi::holds::Holds;
use crate::abi::sees::Sees;
use crate::addition::Addition;
use crate::failure::Failure;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;
use crate::tree::paths::Paths;
use crate::tree::target_paths::TargetPaths;

/// The tree of every module's nodes, with every reference filled (0043, 0090).
#[derive(Getters)]
pub struct Tree<'d> {
    assembled: Assembled<'d>,
}

impl<'d> Tree<'d> {
    /// Empties every reference the base and each addition hold, so that a build starts from the
    /// empty state (0046), then builds the nodes of the base and of each addition (pass 1), fills
    /// each reference by path and each name under a base (pass 2), checks that each range pass 2
    /// filled runs forward, lets each node resolve the names with no base it holds, checks that
    /// each range a node filled runs forward (D24), checks that every reference is filled, and
    /// then checks that every field value, list code and descriptor selector fits its field and
    /// that the frame's event code is as wide as its format (0079, 0085). Each stage collects all
    /// its failures, and one that fails stops the next (0043, 0090): a range that runs backward is
    /// never expanded, and a width is read only through filled references.
    ///
    /// The declarations are borrowed as `&'d mut`, so two trees are never built from them at
    /// once, and a tree resolves only against the references it filled (0046):
    ///
    /// ```compile_fail,E0499
    /// use bedrock_assembly::tree::tree::Tree;
    /// use bedrock_isa::declaration::module::Module;
    ///
    /// fn two_trees(base: &mut Module) {
    ///     let first = Tree::of(base, Vec::new());
    ///     let second = Tree::of(base, Vec::new());
    ///     drop((first, second));
    /// }
    /// ```
    ///
    /// # Errors
    /// The failures of the first stage that fails.
    ///
    /// # Panics
    /// When a width read by the checks, a field's `bits` or a joined pattern's number of bits,
    /// is more than `u32::MAX`.
    pub fn of(
        base: &'d mut ModuleDeclaration,
        mut additions: Vec<Addition<'d>>,
    ) -> Result<Self, Failures<Failure>> {
        Emptier::empty(base);
        for addition in &mut additions {
            addition.empty();
        }
        let mut assembled = Assembled::of(base, additions)?;
        assembled.resolve()?;
        assembled.check_range_order()?;
        assembled.resolve_names()?;
        assembled.check_range_order()?;
        assembled.check_unresolved()?;
        let mut failures = Failures::default();
        failures.keep(assembled.check_field_value_width());
        failures.keep(assembled.check_list_codes());
        failures.keep(assembled.check_descriptor_selectors());
        failures.keep(assembled.check_event_code_width());
        failures.into_result()?;
        Ok(Self { assembled })
    }
}

/// What an `Id` finds in the tree: what the `Paths` of its target type holds at its index (0089).
impl<'d, Target: ?Sized + 'static> Resolve<Target> for Tree<'d>
where
    TargetPaths<'d>: Lookup<Target>,
{
    type Found = <TargetPaths<'d> as Lookup<Target>>::Found;

    fn found(&self, id: Id<Target>) -> &Self::Found {
        Lookup::<Target>::paths(self.assembled.target_paths()).found(id)
    }
}

/// What an ABI tree built on this tree sees of it: the `Paths` of each ISA target type (0049).
impl<'d, Target: ?Sized> Sees<Target> for Tree<'d>
where
    TargetPaths<'d>: Lookup<Target>,
{
    type Found = <TargetPaths<'d> as Lookup<Target>>::Found;

    fn paths(&self) -> &Paths<Target, Self::Found> {
        Lookup::<Target>::paths(self.assembled.target_paths())
    }
}

/// A node or member of any ISA type is held at a path the tree has.
impl Holds for Tree<'_> {
    fn holds(&self, path: &str) -> bool {
        self.assembled
            .target_paths()
            .every_path()
            .contains_key(path)
    }
}
