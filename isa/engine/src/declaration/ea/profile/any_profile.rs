use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::reading::located::Located;

use crate::declaration::ea::profile::Profile;

/// An EA profile of any module. A place that takes an EA profile of any module holds
/// `Reference<dyn AnyProfile>`.
pub trait AnyProfile: Located {}

impl<Kind: Declared> AnyProfile for Profile<Kind> {}
