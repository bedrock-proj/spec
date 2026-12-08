use proc_macro2::TokenStream as Tokens;
use quote::quote;
use syn::{Ident, Type, WherePredicate, parse_quote};

use crate::field::Field;
use crate::names::Names;

/// `Repeats` for the type `ty` of the names (0092): its `where` clause from `predicates`, and the
/// `body` of `find_repeated`, which has the earlier declaration as `__earlier` and the places
/// found as `__found`.
pub fn implement(
    names: &Names,
    ty: &Ident,
    predicates: Vec<WherePredicate>,
    body: &Tokens,
) -> Tokens {
    let (impl_generics, ty_generics, _) = names.generics.split_for_impl();
    let (where_clause, check) = names.where_with(predicates);
    quote! {
        #check

        impl #impl_generics ::bedrock_declaration::augment::repeats::Repeats for #ty #ty_generics #where_clause {
            #[allow(unused_variables, reason = "a declaration that repeats nothing reads neither")]
            fn find_repeated<'__a>(
                &'__a self,
                __earlier: &Self,
                __found: &mut ::std::vec::Vec<&'__a ::bedrock_declaration::failure::place::Place>,
            ) {
                #body
            }
        }
    }
}

/// The predicate that `ty` finds what it repeats.
pub fn repeats(ty: &Type) -> WherePredicate {
    parse_quote!(#ty: ::bedrock_declaration::augment::repeats::Repeats)
}

/// The statement that finds what `later` repeats of `earlier`, of one type.
pub fn compare(later: &Tokens, earlier: &Tokens) -> Tokens {
    quote! {
        ::bedrock_declaration::augment::repeats::Repeats::find_repeated(#later, #earlier, __found);
    }
}

/// The body that finds a value written twice, when both write it.
pub fn find_value() -> Tokens {
    quote!(::bedrock_declaration::augment::repeats::find_value(self, __found);)
}

/// The body of a record, field by field, and the predicates it needs.
pub fn fields(fields: &[Field]) -> (Tokens, Vec<WherePredicate>) {
    let mut statements = Vec::new();
    let mut predicates = Vec::new();
    for Field { name, ty, .. } in fields {
        statements.push(compare(&quote!(&self.#name), &quote!(&__earlier.#name)));
        predicates.push(repeats(ty));
    }
    (quote!(#(#statements)*), predicates)
}
