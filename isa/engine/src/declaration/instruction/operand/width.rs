use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::reading::located::Located;

use crate::declaration::instruction::operand::Operand;
use crate::declaration::size::Size;

/// What gives an operand's width: another operand, whose width it has, or a size. A width place
/// holds `Reference<dyn Width>`.
pub trait Width: Located {}

impl Width for Operand {}

impl<Keys: Declared> Width for Size<Keys> {}
