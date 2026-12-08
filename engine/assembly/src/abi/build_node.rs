/// Writes the `Build` of each of `$declaration => $node`, node kinds of the ABI whose
/// [`Assembled`] is `$assembled`: the node is put at the path it is handed, and its declaration is
/// walked below it. `$assembled` names the ABI root's lifetime `'e`, and may name `'t` and `'d`,
/// those of the trees below.
///
/// [`Assembled`]: crate::abi::assembled::Assembled
#[macro_export]
macro_rules! abi_build_node {
    ($assembled:ty; $($declaration:ty => $node:ident,)*) => {
        $(
            impl<'t, 'd, 'e> ::bedrock_declaration::building::build::Build<'e, $declaration> for $assembled {
                fn build(
                    &mut self,
                    declaration: &'e $declaration,
                    at: ::bedrock_declaration::building::segments::Segments<'e>,
                ) {
                    self.insert::<$declaration>(
                        &at,
                        $node::of(declaration, $crate::tree::node_path::NodePath::of(&at)),
                        ::bedrock_declaration::reading::located::Located::place(declaration),
                    );
                    ::bedrock_declaration::building::children::Children::build_children(
                        declaration,
                        self,
                        &at,
                    );
                }
            }
        )*
    };
}

pub use crate::abi_build_node as build_node;
