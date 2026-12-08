use proc_macro2::TokenStream as Tokens;
use quote::quote;
use syn::{WherePredicate, parse_quote};

use crate::children;
use crate::located;
use crate::names::Names;
use crate::references;
use crate::repeats;

/// What the enum under the item's name reads besides its literal and a `!ref`.
pub struct Reads {
    /// A scalar without a tag is a name.
    pub names: bool,
    /// It is read from keys it shares with other parts.
    pub fields: bool,
}

/// The enum under the item's name, its literal or a reference, when the type is referable; and
/// for every type, what the type under its name implements besides reading.
pub fn outer(names: &Names, reads: &Reads, addition: Option<Tokens>) -> Tokens {
    let Names {
        visibility,
        name,
        literal,
        generics,
        attributes,
        ..
    } = names;
    let (impl_generics, ty_generics, _) = generics.split_for_impl();
    let definition_where = &generics.where_clause;
    let fields_impl = reads.fields.then(|| {
        let (where_clause, check) = names.where_with(vec![parse_quote!(
            #literal #ty_generics: ::bedrock_declaration::reading::from_fields::FromFields
        )]);
        quote! {
            #check

            impl #impl_generics ::bedrock_declaration::reading::from_fields::FromFields for #name #ty_generics #where_clause {
                fn read_fields(
                    fields: &mut ::bedrock_declaration::reading::fields::Fields<'_>,
                    context: &mut ::bedrock_declaration::Context,
                ) -> ::core::result::Result<::core::option::Option<Self>, ::bedrock_declaration::Failures> {
                    <#literal #ty_generics as ::bedrock_declaration::reading::from_fields::FromFields>::read_fields(fields, context)
                        .map(|value| value.map(Self::Literal))
                }

                fn writes_required(
                    fields: &::bedrock_declaration::reading::fields::Fields<'_>,
                    context: &::bedrock_declaration::Context,
                ) -> bool {
                    <#literal #ty_generics as ::bedrock_declaration::reading::from_fields::FromFields>::writes_required(fields, context)
                }
            }
        }
    });
    let augmentable = addition.map(|addition| {
        quote! {
            impl #impl_generics ::bedrock_declaration::augment::augmentable::Augmentable for #name #ty_generics #definition_where {
                type Addition = #addition;
                type AdditionField = ::core::option::Option<#addition>;
            }
        }
    });
    if !names.referable {
        return augmentable.unwrap_or_default();
    }
    let literal_walk = children::walk(&quote!(__literal), &quote!(__at));
    let walk = children::implement(
        names,
        name,
        vec![children::walks(&parse_quote!(#literal #ty_generics))],
        &quote! {
            match self {
                Self::Literal(__literal) => { #literal_walk }
                Self::Reference(_) => {}
            }
        },
    );
    let references = references::referable(names);
    let range_end = references::range_end(names);
    let located = located::referable(names);
    let from_yaml = from_yaml(names, reads);
    // Two literals compare as their type; a reference is a value, written twice when both write
    // one (0092).
    let compare = repeats::compare(&quote!(__later), &quote!(__earlier));
    let value = repeats::find_value();
    let repeats = repeats::implement(
        names,
        name,
        vec![repeats::repeats(&parse_quote!(#literal #ty_generics))],
        &quote! {
            match (self, __earlier) {
                (Self::Literal(__later), Self::Literal(__earlier)) => { #compare }
                _ => { #value }
            }
        },
    );
    quote! {
        #(#attributes)*
        #[derive(Debug)]
        #visibility enum #name #generics #definition_where {
            Literal(#literal #ty_generics),
            Reference(::bedrock_declaration::reference::Reference<#name #ty_generics>),
        }

        #from_yaml

        impl #impl_generics ::bedrock_declaration::reference::referable::Referable for #name #ty_generics #definition_where {
            fn path(&self) -> ::core::option::Option<&::bedrock_declaration::reference::path::Path> {
                match self {
                    Self::Literal(_) => ::core::option::Option::None,
                    Self::Reference(reference) => ::core::option::Option::Some(reference.path()),
                }
            }
        }

        #walk
        #references
        #range_end
        #located
        #repeats
        #fields_impl
        #augmentable
    }
}

/// `FromYaml` for the enum of a referable type: a `!ref`, a name when it `reads` names, or its
/// literal.
fn from_yaml(names: &Names, reads: &Reads) -> Tokens {
    let Names {
        name,
        literal,
        generics,
        ..
    } = names;
    let (impl_generics, ty_generics, _) = generics.split_for_impl();
    let reads_literal: WherePredicate =
        parse_quote!(#literal #ty_generics: ::bedrock_declaration::reading::from_yaml::FromYaml);
    let (where_clause, check) = names.where_with(vec![reads_literal]);
    let name_branch = reads.names.then(|| {
        quote! {
            if let ::core::option::Option::Some(reference) =
                ::bedrock_declaration::reference::Reference::read_name_scalar(yaml, context)
            {
                return reference.map(Self::Reference);
            }
        }
    });
    quote! {
        #check

        impl #impl_generics ::bedrock_declaration::reading::from_yaml::FromYaml for #name #ty_generics #where_clause {
            fn read_yaml(
                yaml: &::bedrock_declaration::saphyr::MarkedYamlOwned,
                context: &mut ::bedrock_declaration::Context,
            ) -> ::core::result::Result<Self, ::bedrock_declaration::Failures> {
                if let ::core::option::Option::Some(reference) =
                    ::bedrock_declaration::reference::Reference::read_tagged(yaml, context)
                {
                    return reference.map(Self::Reference);
                }
                #name_branch
                <#literal #ty_generics as ::bedrock_declaration::reading::from_yaml::FromYaml>::read_yaml(yaml, context)
                    .map(Self::Literal)
            }

            /// A `!ref` or a name is no mapping, so it writes what is required.
            fn writes_required(
                yaml: &::bedrock_declaration::saphyr::MarkedYamlOwned,
                context: &::bedrock_declaration::Context,
            ) -> bool {
                <#literal #ty_generics as ::bedrock_declaration::reading::from_yaml::FromYaml>::writes_required(yaml, context)
            }
        }
    }
}
