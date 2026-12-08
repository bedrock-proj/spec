use std::collections::HashSet;

use bedrock_declaration::reference::id::Id;

use crate::failure::kind::Kind;
use crate::tree::lookup::Lookup;

/// The `Paths` of each of an ABI's own target types, as `target_paths!` declares them: the path of
/// every node and member of the ABI, of any type, kept as each is added (0049, 0089).
pub trait EveryPath: Default {
    /// The path of every node and member of the ABI, of any type.
    fn every_path(&self) -> &HashSet<String>;

    /// Adds `found` at `path` to the `Paths` of `Target`, and the path to every path.
    ///
    /// # Errors
    /// [`Kind::Repeated`] when `path` is in the `Paths` of `Target` already.
    fn insert<Target: ?Sized>(
        &mut self,
        path: String,
        found: <Self as Lookup<Target>>::Found,
    ) -> Result<Id<Target>, Kind>
    where
        Self: Lookup<Target>;
}
