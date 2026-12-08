use bedrock_declaration::failure::failures::Failures;

use crate::failure::Failure;
use crate::tree::assembled::Assembled;

/// A node kind whose declaration holds names with no base: the node finds what each names from
/// its own path, in the `Paths` of the name's target type (0090).
pub trait ResolveNames<'d> {
    /// Fills each name the node's declarations hold, each seen from its declaration's module;
    /// one its module does not see fails at its place, and one found nowhere is left to the check
    /// that every reference is filled.
    fn resolve_names(&self, assembled: &Assembled<'d>, failures: &mut Failures<Failure>);
}
