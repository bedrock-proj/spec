use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::reference::references::References;
use bedrock_isa::declaration::ea::profile::form::{Form as FormDeclaration, FormAddition};

use crate::name::names::Names;

/// A part of an EA form, as its node keeps it: the declaration of a module that declares it, or
/// an addition a later module writes to it (0071, 0092). The names it holds, its components'
/// `field`s, are fields of the form (0090).
pub trait FormNames<'d> {
    /// Hands each name the part holds to `names`, whose holder is the form's node.
    fn resolve_form_names(&self, names: &mut Names<'_, 'd>);
}

impl<'d, Kind> FormNames<'d> for FormDeclaration<Kind>
where
    Kind: Declared,
    Self: for<'a> References<Names<'a, 'd>>,
{
    fn resolve_form_names(&self, names: &mut Names<'_, 'd>) {
        self.resolve_references(names);
    }
}

impl<'d, Kind> FormNames<'d> for FormAddition<Kind>
where
    Kind: Declared,
    Self: for<'a> References<Names<'a, 'd>>,
{
    fn resolve_form_names(&self, names: &mut Names<'_, 'd>) {
        self.resolve_references(names);
    }
}
