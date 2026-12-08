/// Declares an ABI's `TargetPaths`: the `Paths` of each of its own target types, a field each,
/// with its `Lookup`, and the `Sees` of `$assembled`, the ABI's [`Assembled`], for it. The
/// `Paths` of a type is written once, as one line `field: Target => Found,`. `$assembled` and each
/// `Found` name the ABI root's lifetime `'e`; `$assembled` may also name `'t` and `'d`, those of
/// the trees below.
///
/// [`Assembled`]: crate::abi::assembled::Assembled
#[macro_export]
macro_rules! abi_target_paths {
    ($assembled:ty; $($field:ident: $target:ty => $found:ty,)*) => {
        /// The `Paths` of each of the ABI's own target types: a node kind or a member's type
        /// (0049, 0089). Those of the trees below are theirs, which the ABI's tree is given and
        /// does not change.
        #[derive(Default)]
        pub struct TargetPaths<'e> {
            $(
                $field: $crate::tree::paths::Paths<$target, $found>,
            )*
            /// The path of every node and member of the ABI, of any type.
            every_path: ::std::collections::HashSet<String>,
        }

        $(
            impl<'e> $crate::tree::lookup::Lookup<$target> for TargetPaths<'e> {
                type Found = $found;

                fn paths(&self) -> &$crate::tree::paths::Paths<$target, Self::Found> {
                    &self.$field
                }

                fn paths_mut(&mut self) -> &mut $crate::tree::paths::Paths<$target, Self::Found> {
                    &mut self.$field
                }
            }

            impl<'t, 'd, 'e> $crate::abi::sees::Sees<$target> for $assembled {
                type Found = $found;

                fn paths(&self) -> &$crate::tree::paths::Paths<$target, Self::Found> {
                    $crate::tree::lookup::Lookup::<$target>::paths(self.target_paths())
                }
            }
        )*

        impl $crate::abi::every_path::EveryPath for TargetPaths<'_> {
            fn every_path(&self) -> &::std::collections::HashSet<String> {
                &self.every_path
            }

            fn insert<Target: ?Sized>(
                &mut self,
                path: String,
                found: <Self as $crate::tree::lookup::Lookup<Target>>::Found,
            ) -> ::core::result::Result<
                ::bedrock_declaration::reference::id::Id<Target>,
                $crate::failure::kind::Kind,
            >
            where
                Self: $crate::tree::lookup::Lookup<Target>,
            {
                let id = $crate::tree::lookup::Lookup::<Target>::paths_mut(self)
                    .insert(path.clone(), found)?;
                self.every_path.insert(path);
                Ok(id)
            }
        }
    };
}

pub use crate::abi_target_paths as target_paths;
