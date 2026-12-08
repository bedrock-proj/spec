use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::reading::located::Located;

use crate::declaration::size::Size;

/// A size of any module: the base's or an extension's, whose entries have keys of its own. A place
/// that takes a size of any module holds `Reference<dyn AnySize>`.
pub trait AnySize: Located {}

impl<Keys: Declared> AnySize for Size<Keys> {}
