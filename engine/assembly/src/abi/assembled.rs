use bedrock_declaration::building::adds::Adds;
use bedrock_declaration::building::children::Children;
use bedrock_declaration::building::segments::Segments;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::failure::place::Place;
use bedrock_declaration::reference::emptier::Emptier;
use bedrock_declaration::reference::id::Id;
use bedrock_declaration::reference::references::References;
use derive_getters::Getters;

use crate::abi::every_path::EveryPath;
use crate::abi::holds::Holds;
use crate::abi::resolver::Resolver;
use crate::abi::sees::Sees;
use crate::check::range_order::reversed::Reversed;
use crate::check::unresolved::unfilled::Unfilled;
use crate::failure::Failure;
use crate::failure::kind::Kind;
use crate::tree::lookup::Lookup;
use crate::tree::paths::Paths;

/// An ABI's tree as it is built: a node for each child its root reads, and each node and member
/// in the `Paths` of the ABI's target types, `TargetPaths`, on top of `Below`, the tree it is built
/// on (0049, 0089). An ABI is one module (0092) and sees every module (0043).
#[derive(Getters)]
pub struct Assembled<'t, 'e, Below: ?Sized, Root, TargetPaths> {
    #[getter(skip)]
    below: &'t Below,
    #[getter(skip)]
    root: &'e Root,
    target_paths: TargetPaths,
    #[getter(skip)]
    failures: Failures<Failure>,
}

impl<'t, 'e, Below, Root, TargetPaths> Assembled<'t, 'e, Below, Root, TargetPaths>
where
    Below: Holds + ?Sized,
    TargetPaths: EveryPath,
{
    /// Empties every reference `root` holds, so that a build starts from the empty state (0046),
    /// then builds the nodes of the ABI from `root`, read at `at` (pass 1), fills each reference
    /// by path and each name under a base, into the trees below or the ABI's own (pass 2), checks
    /// that each range pass 2 filled runs forward, lets `resolve_names` have the ABI's nodes
    /// resolve the names with no base they hold (0090), and checks that every reference is
    /// filled. Each stage collects all its failures, and one that fails stops the next (0043).
    ///
    /// `root` is borrowed as `&'e mut`, so two trees are never built from it at once (0046).
    ///
    /// # Errors
    /// The failures of the first stage that fails: in pass 1, a path built twice or an item read
    /// as an addition, which adds to nothing; in pass 2, a reference that finds nothing or finds a
    /// node or member of another kind; a range that runs backward; a reference with no target.
    pub fn of(
        below: &'t Below,
        root: &'e mut Root,
        at: &Segments<'e>,
        resolve_names: impl FnOnce(&Self),
    ) -> Result<Self, Failures<Failure>>
    where
        Root: Children<'e, Self>
            + References<Emptier>
            + for<'a> References<Resolver<'a, Self>>
            + for<'a> References<Reversed<'a>>
            + for<'a> References<Unfilled<'a>>,
    {
        Emptier::empty(root);
        let root: &'e Root = root;
        let mut assembled = Self {
            below,
            root,
            target_paths: TargetPaths::default(),
            failures: Failures::default(),
        };
        root.build_children(&mut assembled, at);
        std::mem::take(&mut assembled.failures).into_result()?;
        assembled.resolve()?;
        assembled.check_range_order()?;
        resolve_names(&assembled);
        assembled.check_unresolved()?;
        Ok(assembled)
    }

    /// The tree the ABI's nodes are built on, for the `'t` it is borrowed for; `derive_getters`
    /// would ask for `&'t self`.
    #[must_use]
    pub fn below(&self) -> &'t Below {
        self.below
    }

    /// The declaration of the ABI's root. `derive_getters` would ask for `&'e self`, which an
    /// `Assembled` invariant in `'e` cannot give.
    #[must_use]
    pub fn root(&self) -> &'e Root {
        self.root
    }

    /// The `Id` of the node or member of type `Target` at `path`, of a tree below or the ABI's.
    #[must_use]
    pub fn find<Target: ?Sized>(&self, path: &str) -> Option<Id<Target>>
    where
        Self: Sees<Target>,
    {
        Sees::<Target>::paths(self).find(path)
    }

    /// What `id` finds in the `Paths` of `Target`.
    #[must_use]
    pub fn found<Target: ?Sized + 'static>(&self, id: Id<Target>) -> &<Self as Sees<Target>>::Found
    where
        Self: Sees<Target>,
    {
        Sees::<Target>::paths(self).found(id)
    }

    /// Puts `found`, built at `at`, at its path in the `Paths` of `Target`. A path already there
    /// fails at the place of the name `at` ends in, when a list writes it, and otherwise at
    /// `declaration`, the place of what was built (0091).
    pub fn insert<Target: ?Sized>(
        &mut self,
        at: &Segments<'e>,
        found: <TargetPaths as Lookup<Target>>::Found,
        declaration: &'e Place,
    ) where
        TargetPaths: Lookup<Target>,
    {
        if let Err(kind) = self.target_paths.insert::<Target>(at.text(), found) {
            let place = at.place().unwrap_or(declaration);
            self.failures.push(Failure::new(kind, Some(place.clone())));
        }
    }

    /// Fills every reference by path, full or relative, and every name under a base, in the trees
    /// below or the ABI's own. A name with no base is left to the node that holds it (0090).
    fn resolve(&self) -> Result<(), Failures<Failure>>
    where
        Root: for<'a> References<Resolver<'a, Self>>,
    {
        let mut failures = Failures::default();
        self.root
            .resolve_references(&mut Resolver::of(self, &mut failures));
        failures.into_result()
    }

    /// Fails each range of names whose two ends are filled and whose start comes after its end in
    /// the order of what they name (D24). Every ABI range end is a name under a base, filled by
    /// pass 2, so this runs once, after pass 2.
    fn check_range_order(&self) -> Result<(), Failures<Failure>>
    where
        Root: for<'a> References<Reversed<'a>>,
    {
        let mut failures = Failures::default();
        self.root
            .resolve_references(&mut Reversed::of(&mut failures));
        failures.into_result()
    }

    /// Fails each reference with no target, at its place: a name no node resolved (0090).
    fn check_unresolved(&self) -> Result<(), Failures<Failure>>
    where
        Root: for<'a> References<Unfilled<'a>>,
    {
        let mut failures = Failures::default();
        self.root
            .resolve_references(&mut Unfilled::of(&mut failures));
        failures.into_result()
    }
}

/// A node or member is held at a path when a tree below holds it or the ABI does.
impl<Below, Root, TargetPaths> Holds for Assembled<'_, '_, Below, Root, TargetPaths>
where
    Below: Holds + ?Sized,
    TargetPaths: EveryPath,
{
    fn holds(&self, path: &str) -> bool {
        self.below.holds(path) || self.target_paths.every_path().contains(path)
    }
}

/// The `Paths` of a target type of a tree below: the ISA tree's for an ISA type, the ELF tree's
/// for an ELF type (0049). The ABI's own types are seen through the `Sees` `target_paths!` writes.
impl<Below, Root, TargetPaths, Target> Sees<Target> for Assembled<'_, '_, Below, Root, TargetPaths>
where
    Below: Sees<Target> + ?Sized,
    Target: ?Sized,
{
    type Found = Below::Found;

    fn paths(&self) -> &Paths<Target, Self::Found> {
        Sees::<Target>::paths(self.below)
    }
}

/// An ABI is one module, so an item read as an addition adds to nothing: it fails `NoTarget` at
/// its place (0092).
impl<'e, Below: ?Sized, Root, TargetPaths> Adds<'e>
    for Assembled<'_, 'e, Below, Root, TargetPaths>
{
    fn add(&mut self, addition: &'e Place, _at: &Segments<'e>) {
        self.failures
            .push(Failure::new(Kind::NoTarget, Some(addition.clone())));
    }
}
