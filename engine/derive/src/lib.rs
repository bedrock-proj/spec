//! `#[declaration]`: a declaration type that holds its value or a reference to one.
//!
//! The item is written as its literal form. The macro gives out:
//! - for a type some place points at as declared elsewhere (`referable`), an enum of the item's
//!   name with a `Literal` and a `Reference` branch, and the literal form under the name with
//!   `Literal` after it; for any other type, the literal form under the item's name;
//! - for a record, its addition under the name with `Addition` after it (0071); a record marked
//!   `joined` is handed to the builder, and so is its addition, instead of walked into: the
//!   builder keeps the record at the path it is walked at and joins each addition walked at that
//!   path to it (0048);
//! - the walk that hands each child to its builder and the walk that hands each reference to its
//!   resolver (0088);
//! - the reading impls, each bounded by what it reads, and `Declared` on every type parameter;
//! - `Located` and the place each type keeps: a record's in a field `place`, a word's in its
//!   variant (0091). A record with no file of its own (`root`) read no YAML and keeps none.
#![expect(
    clippy::disallowed_macros,
    reason = "quote! builds tokens with stringify!; no identifier becomes data"
)]

mod children;
mod enumeration;
mod field;
mod located;
mod marks;
mod names;
mod outer;
mod record;
mod references;
mod repeats;
mod variant;

use proc_macro::TokenStream;
use syn::{Error, Item, parse_macro_input};

use crate::marks::Marks;

#[proc_macro_attribute]
pub fn declaration(attribute: TokenStream, item: TokenStream) -> TokenStream {
    let mut marks = Marks::default();
    let parser = syn::meta::parser(|meta| {
        if meta.path.is_ident("scalar") {
            marks.scalar = true;
            Ok(())
        } else if meta.path.is_ident("referable") {
            marks.referable = true;
            Ok(())
        } else if meta.path.is_ident("root") {
            marks.root = true;
            Ok(())
        } else if meta.path.is_ident("joined") {
            marks.joined = true;
            Ok(())
        } else {
            Err(meta.error("`declaration` takes `scalar`, `referable`, `root` and `joined`"))
        }
    });
    parse_macro_input!(attribute with parser);
    let item = parse_macro_input!(item as Item);
    let expanded = match item {
        Item::Struct(item) => record::expand(item, marks),
        Item::Enum(item) if !marks.scalar && !marks.root && !marks.joined => {
            enumeration::expand(item, marks.referable)
        }
        other => Err(Error::new_spanned(
            other,
            "`declaration` takes a struct, or an enum without `scalar`, `root` or `joined`",
        )),
    };
    expanded.unwrap_or_else(Error::into_compile_error).into()
}
