pub mod assembled;
pub mod lookup;
pub mod module_order;
pub mod node_path;
pub mod paths;
pub mod placed;
pub mod target_paths;
#[expect(
    clippy::module_inception,
    reason = "the type `Tree` is the file `tree.rs` (0051), inside the module of the tree"
)]
pub mod tree;
