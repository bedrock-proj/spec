//! An EA form's names: its components' `field`s, fields of the form, in its declarations and in
//! each addition a later module writes to it, seen from the module that writes them (0090).

pub mod any_form_names;
pub mod form_names;

use bedrock_declaration::failure::failures::Failures;

use crate::failure::Failure;
use crate::name::ea::profile::form::form_names::FormNames;
use crate::name::resolve_names::ResolveNames;
use crate::name::{resolve_added, resolve_kept};
use crate::node::ea::profile::form::Form;
use crate::node::node::Node;
use crate::tree::assembled::Assembled;

impl<'d> ResolveNames<'d> for Form<'d> {
    fn resolve_names(&self, assembled: &Assembled<'d>, failures: &mut Failures<Failure>) {
        resolve_kept(self, assembled, failures, |declaration, names| {
            declaration.resolve_form_names(names);
        });
        resolve_added(
            self.path(),
            self.additions(),
            assembled,
            failures,
            FormNames::resolve_form_names,
        );
    }
}
