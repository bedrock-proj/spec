use bedrock_declaration::building::children::Children;
use bedrock_declaration::reference::emptier::Emptier;
use bedrock_declaration::reference::references::References;

use crate::check::range_order::reversed::Reversed;
use crate::check::unresolved::unfilled::Unfilled;
use crate::reference::resolver::Resolver;
use crate::tree::assembled::Assembled;

/// What a module's declaration offers step 3: its children walked into an [`Assembled`] by pass
/// 1, its references emptied by an [`Emptier`] before a build, handed to a [`Resolver`] by pass 2,
/// to a [`Reversed`] by the check that each range runs forward, and to an [`Unfilled`] by the check
/// that each is filled. Each extension crate's module type is one, with no list of them here; the
/// base's module type is one too, so the base's declaration and each addition are walked alike.
pub trait ExtensionModule<'d>:
    Children<'d, Assembled<'d>>
    + References<Emptier>
    + for<'a> References<Resolver<'a, 'd>>
    + for<'a> References<Reversed<'a>>
    + for<'a> References<Unfilled<'a>>
{
}

impl<'d, T> ExtensionModule<'d> for T where
    T: Children<'d, Assembled<'d>>
        + References<Emptier>
        + for<'a> References<Resolver<'a, 'd>>
        + for<'a> References<Reversed<'a>>
        + for<'a> References<Unfilled<'a>>
{
}
