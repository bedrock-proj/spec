//! What the ELF ABI and the C ABI share: each is one module whose tree is built on the tree below
//! it, sees every module (0043), and fills its references from its own `Paths` and those of the
//! trees below (0049). Each ABI crate gives its own `TargetPaths`, the `Build` of its node kinds,
//! its nodes and its `Tree::of`.

pub mod assembled;
pub mod build_node;
pub mod child;
pub mod every_path;
pub mod holds;
pub mod member;
pub mod resolver;
pub mod sees;
pub mod target_paths;
