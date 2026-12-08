use bedrock_isa::declaration::ea::profile::form::any_form::AnyForm;

use crate::name::ea::profile::form::form_names::FormNames;

/// An EA form of any module, as its node keeps it: a form whose names it resolves as a part of
/// itself (0090).
pub trait AnyFormNames<'d>: AnyForm + FormNames<'d> {}

impl<'d, Form: AnyForm + FormNames<'d>> AnyFormNames<'d> for Form {}
