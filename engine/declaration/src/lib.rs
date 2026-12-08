//! Stage-1 reading and the declaration types shared by every module.

extern crate self as bedrock_declaration;

pub mod augment;
pub mod building;
pub mod collection;
pub mod failure;
pub mod layout;
pub mod map;
pub mod reading;
pub mod reference;
pub mod set;
pub mod table;
pub mod value;

pub use bedrock_derive::declaration;
pub use failure::Failure;
pub use failure::failures::Failures;
pub use reading::context::Context;
pub use saphyr;
