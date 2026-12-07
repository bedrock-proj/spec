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

#[declaration]
pub struct Root {
    #[child(directory = ".", part = "atomics")]
    atomics: Atomics,
    #[child(directory = ".", part = "call_relocation")]
    call_relocation: CallRelocation,
    #[child(directory = "helpers", list = "helper.yaml")]
    helpers: DirectoryCollection<Helper>,
    #[child(directory = ".", part = "memory_order")]
    memory_order: MemoryOrder,
    #[child(directory = "registers", part = "preservation")]
    register_preservation: Preservation,
    #[child(directory = "registers", part = "return")]
    register_return: Return,
    #[child(directory = ".", part = "stack")]
    stack: Stack,
    #[child(directory = ".", part = "types")]
    types: Types,
}
