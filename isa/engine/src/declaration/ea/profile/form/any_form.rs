use bedrock_declaration::augment::declared::Declared;

use crate::declaration::ea::profile::form::Form;

/// An EA form of any module. A place that takes an EA form of any module holds
/// `Reference<dyn AnyForm>`.
pub trait AnyForm {}

impl<Kind: Declared> AnyForm for Form<Kind> {}
