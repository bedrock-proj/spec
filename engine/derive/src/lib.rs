//! `#[declaration]`: a declaration type that holds its value or a reference to one.
//!
//! The item is written as its literal form. The macro gives out:
//! - an enum of the item's name with a `Literal` and a `Reference` branch;
//! - the literal form under the name with `Literal` after it;
//! - for a record, its addition under the name with `Addition` after it (0071);
//! - the reading impls, each bounded by what it reads, and `Declared` on every type parameter.
#![expect(
    clippy::disallowed_macros,
    reason = "quote! builds tokens with stringify!; no identifier becomes data"
)]

mod enumeration;
mod field;
mod names;
mod outer;
mod record;
mod variant;

use proc_macro::TokenStream;
use syn::{Error, Item, parse_macro_input};

#[proc_macro_attribute]
pub fn declaration(attribute: TokenStream, item: TokenStream) -> TokenStream {
    let mut scalar = false;
    let parser = syn::meta::parser(|meta| {
        if meta.path.is_ident("scalar") {
            scalar = true;
            Ok(())
        } else {
            Err(meta.error("`declaration` takes only `scalar`"))
        }
    });
    parse_macro_input!(attribute with parser);
    let item = parse_macro_input!(item as Item);
    let expanded = match item {
        Item::Struct(item) => record::expand(item, scalar),
        Item::Enum(item) if !scalar => enumeration::expand(item),
        other => Err(Error::new_spanned(
            other,
            "`declaration` takes a struct, or an enum without `scalar`",
        )),
    };
    expanded.unwrap_or_else(Error::into_compile_error).into()
}
