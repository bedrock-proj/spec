//! The node tree built from the declarations of every module.

// TODO: remove once the library names a type of this crate (ADR 0044: the assembly crate depends on every ISA crate).
use bedrock_vector as _;
// TODO: remove once the library names a type of this crate (ADR 0044: the assembly crate depends on every ISA crate).
use bedrock_vectorfp as _;

pub mod abi;
pub mod addition;
pub mod check;
pub mod extension_module;
pub mod failure;
pub mod module;
pub mod name;
pub mod node;
pub mod reference;
pub mod tree;
