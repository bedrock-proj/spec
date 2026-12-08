use bedrock_declaration::reading::located::Located;

use crate::declaration::register::role::Role;

/// The registers a module names by what they do, of any module. No place points at the roles:
/// every module's are declared at one path and join there (0092), so the one role node is found
/// among the nodes kept as `dyn AnyRole`.
pub trait AnyRole: Located {}

impl AnyRole for Role {}
