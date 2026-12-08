//! The ELF ABI's nodes (0049): each kind borrows its declaration and holds its path.

pub mod code_model;
pub mod dwarf;
pub mod got;
pub mod header;
pub mod plt;
pub mod properties;
pub mod relocation;
pub mod section_flags;
pub mod tcb;
pub mod tls;
pub mod tlsdesc;
