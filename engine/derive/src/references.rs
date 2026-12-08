use proc_macro2::TokenStream as Tokens;
use quote::quote;
use syn::{Ident, Type, WherePredicate, parse_quote};

use crate::children;
use crate::field::Field;
use crate::names::Names;

/// `References` for the type `ty` of the names: its generics, `where` clause and the predicates
/// the walk needs, and the `body` of `resolve_references`, which has the resolver as `__resolver`.
pub fn implement(
    names: &Names,
    ty: &Ident,
    predicates: Vec<WherePredicate>,
    body: &Tokens,
) -> Tokens {
    let mut generics = names.generics.clone();
    generics.params.push(parse_quote!(__R));
    let (impl_generics, _, _) = generics.split_for_impl();
    let (_, ty_generics, _) = names.generics.split_for_impl();
    let where_clause = names.where_clause(predicates);
    quote! {
        impl #impl_generics ::bedrock_declaration::reference::references::References<__R> for #ty #ty_generics #where_clause {
            fn resolve_references(&self, __resolver: &mut __R) {
                #body
            }
        }
    }
}

/// The predicate that `ty` is walked.
pub fn walks(ty: &Type) -> WherePredicate {
    parse_quote!(#ty: ::bedrock_declaration::reference::references::References<__R>)
}

/// The statement that walks the value `place` of the walked type into its references.
pub fn walk(place: &Tokens) -> Tokens {
    quote! {
        ::bedrock_declaration::reference::references::References::<__R>::resolve_references(#place, __resolver);
    }
}

/// The body that walks every field with a source, and the predicates it needs. `walked` is the
/// type a field's walk is asked of. A field without a source is a scalar's value, which holds no
/// reference.
fn steps(fields: &[Field], walked: impl Fn(&Type) -> Type) -> (Tokens, Vec<WherePredicate>) {
    let mut statements = Vec::new();
    let mut predicates = Vec::new();
    for Field {
        name, ty, source, ..
    } in fields
    {
        if source.is_some() {
            statements.push(walk(&quote!(&self.#name)));
            predicates.push(walks(&walked(ty)));
        }
    }
    (quote!(#(#statements)*), predicates)
}

/// The walk of a record's fields.
pub fn fields(fields: &[Field]) -> (Tokens, Vec<WherePredicate>) {
    steps(fields, Type::clone)
}

/// The walk of a record's addition: what each field adds.
pub fn additions(fields: &[Field]) -> (Tokens, Vec<WherePredicate>) {
    steps(fields, children::optional_addition)
}

/// The walk of the enum a referable type is: the literal is walked into, a reference is handed
/// to the resolver as a reference to the type itself.
pub fn referable(names: &Names) -> Tokens {
    let Names { name, literal, .. } = names;
    let (_, ty_generics, _) = names.generics.split_for_impl();
    implement(
        names,
        name,
        vec![
            walks(&parse_quote!(#literal #ty_generics)),
            parse_quote!(__R: ::bedrock_declaration::reference::fill::Fill<#name #ty_generics>),
        ],
        &quote! {
            match self {
                Self::Literal(__literal) => {
                    ::bedrock_declaration::reference::references::References::<__R>::resolve_references(__literal, __resolver);
                }
                Self::Reference(__reference) => {
                    ::bedrock_declaration::reference::fill::Fill::<#name #ty_generics>::fill(__resolver, __reference);
                }
            }
        },
    )
}

/// What a range of a referable type hands its resolver: both ends when both are references,
/// nothing when either is written in place (D24).
pub fn range_end(names: &Names) -> Tokens {
    let Names { name, .. } = names;
    let mut generics = names.generics.clone();
    generics.params.push(parse_quote!(__R));
    let (impl_generics, _, _) = generics.split_for_impl();
    let (_, ty_generics, _) = names.generics.split_for_impl();
    let where_clause = names.where_clause(vec![
        parse_quote!(__R: ::bedrock_declaration::reference::fill::Fill<#name #ty_generics>),
    ]);
    quote! {
        impl #impl_generics ::bedrock_declaration::set::range_end::RangeEnd<__R> for #name #ty_generics #where_clause {
            fn fill_range(
                start: &Self,
                end: &Self,
                place: &::bedrock_declaration::failure::place::Place,
                resolver: &mut __R,
            ) {
                if let (Self::Reference(start), Self::Reference(end)) = (start, end) {
                    ::bedrock_declaration::reference::fill::Fill::<#name #ty_generics>::fill_range(resolver, place, start, end);
                }
            }
        }
    }
}
