use proc_macro2::TokenStream as Tokens;
use quote::quote;
use syn::{Ident, Type, WherePredicate, parse_quote};

use crate::names::Names;

/// The type of the place a declaration keeps (0091).
pub fn place_type() -> Tokens {
    quote!(::bedrock_declaration::failure::place::Place)
}

/// `Located` for the type `ty` of the names: its generics, `where` clause with those of
/// `predicates` that name a parameter, and the `body` of `place`.
pub fn implement(
    names: &Names,
    ty: &Ident,
    predicates: Vec<WherePredicate>,
    body: &Tokens,
) -> Tokens {
    let (impl_generics, ty_generics, _) = names.generics.split_for_impl();
    let (where_clause, check) = names.where_with(predicates);
    let place = place_type();
    quote! {
        #check

        impl #impl_generics ::bedrock_declaration::reading::located::Located for #ty #ty_generics #where_clause {
            fn place(&self) -> &#place {
                #body
            }
        }
    }
}

/// `Located` for a record of the names, which keeps its place in the field `place`.
pub fn record(names: &Names, ty: &Ident) -> Tokens {
    implement(names, ty, Vec::new(), &quote!(&self.place))
}

/// The predicate that `ty` is located.
pub fn located(ty: &Type) -> WherePredicate {
    parse_quote!(#ty: ::bedrock_declaration::reading::located::Located)
}

/// The expression that is the place of the value `item`.
pub fn place_of(item: &Tokens) -> Tokens {
    quote!(::bedrock_declaration::reading::located::Located::place(#item))
}

/// `Located` for the enum a referable type is: a literal is where its literal was read, a
/// reference where the reference was.
pub fn referable(names: &Names) -> Tokens {
    let Names { name, literal, .. } = names;
    let (_, ty_generics, _) = names.generics.split_for_impl();
    let literal_place = place_of(&quote!(__literal));
    implement(
        names,
        name,
        vec![located(&parse_quote!(#literal #ty_generics))],
        &quote! {
            match self {
                Self::Literal(__literal) => #literal_place,
                Self::Reference(__reference) => __reference.place(),
            }
        },
    )
}
