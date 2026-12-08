use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;

use crate::declaration::atomics::Atomics;
use crate::declaration::call_relocation::CallRelocation;
use crate::declaration::helper::Helper;
use crate::declaration::memory_order::MemoryOrder;
use crate::declaration::registers::preservation::Preservation;
use crate::declaration::registers::r#return::Return;
use crate::declaration::stack::Stack;
use crate::declaration::types::Types;

#[declaration(root)]
pub struct Root {
    #[child(directory = ".", file = "atomics.yaml", part = "atomics")]
    atomics: Atomics,
    #[child(
        directory = ".",
        file = "call_relocation.yaml",
        part = "call_relocation"
    )]
    call_relocation: CallRelocation,
    #[child(directory = "helpers", list = "helper.yaml", item = "helper.yaml")]
    helpers: DirectoryCollection<Helper>,
    #[child(directory = ".", file = "memory_order.yaml", part = "memory_order")]
    memory_order: MemoryOrder,
    #[child(
        directory = "registers",
        file = "preservation.yaml",
        part = "preservation"
    )]
    register_preservation: Preservation,
    #[child(directory = "registers", file = "return.yaml", part = "return")]
    register_return: Return,
    #[child(directory = ".", file = "stack.yaml", part = "stack")]
    stack: Stack,
    #[child(directory = ".", file = "types.yaml", part = "types")]
    types: Types,
}
