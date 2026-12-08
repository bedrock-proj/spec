use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::stack::Stack as StackDeclaration;
use bedrock_assembly::abi::child::child;

/// The stack (`c/abi/stack`).
#[derive(Getters)]
pub struct Stack<'d> {
    declaration: &'d StackDeclaration,
    path: NodePath,
}

impl<'d> Stack<'d> {
    #[must_use]
    pub fn of(declaration: &'d StackDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Stack);
