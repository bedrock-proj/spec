use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::reading::located::Located;

use crate::declaration::ea::profile::form::Form;

/// An EA form of any module. A place that takes an EA form of any module holds
/// `Reference<dyn AnyForm>`.
pub trait AnyForm: Located {}

impl<Kind: Declared> AnyForm for Form<Kind> {}
