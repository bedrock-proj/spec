pub mod bit_layout;
pub mod control_registers;
pub mod cpuid;
pub mod data_format;
pub mod declarations;
pub mod ea;
pub mod event;
pub mod extension;
pub mod instruction;
pub mod keeps;
pub mod landing;
pub mod member;
pub mod memory;
pub mod module;
#[expect(
    clippy::module_inception,
    reason = "the trait `Node` is the file `node.rs` (0051), inside the module of the nodes"
)]
pub mod node;
pub mod opcode_space;
pub mod record;
pub mod register;
pub mod table;
pub mod trigger;
