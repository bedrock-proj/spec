use proc_macro2::TokenStream as Tokens;
use quote::quote;
use syn::{WherePredicate, parse_quote};

use crate::names::Names;

/// What the enum under the item's name reads besides its literal and a `!ref`.
pub struct Reads {
    /// A `!ref` scalar is a reference; a shorthand reads it as its value instead.
    pub references: bool,
    /// A scalar without a tag is a name.
    pub names: bool,
    /// It is read from keys it shares with other parts.
    pub fields: bool,
}

/// The enum under the item's name: its literal or a reference.
pub fn outer(names: &Names, reads: &Reads, addition: Option<Tokens>) -> Tokens {
    let Names {
        visibility,
        name,
        literal,
        generics,
        attributes,
        options,
        ..
    } = names;
    let (impl_generics, ty_generics, _) = generics.split_for_impl();
    let definition_where = &generics.where_clause;
    let reads_literal: WherePredicate =
        parse_quote!(#literal #ty_generics: ::bedrock_declaration::reading::from_yaml::FromYaml);
    let from_yaml_where = names.where_with(vec![reads_literal]);
    let reference_branch = reads.references.then(|| {
        quote! {
            if let ::core::option::Option::Some(reference) =
                ::bedrock_declaration::reference::Reference::read_tagged(yaml, context)
            {
                return reference.map(Self::Reference);
            }
        }
    });
    let name_branch = (reads.references && reads.names).then(|| {
        quote! {
            if let ::core::option::Option::Some(reference) =
                ::bedrock_declaration::reference::Reference::read_name_scalar(yaml, context)
            {
                return reference.map(Self::Reference);
            }
        }
    });
    let fields_impl = reads.fields.then(|| {
        let where_clause = names.where_with(vec![parse_quote!(
            #literal #ty_generics: ::bedrock_declaration::reading::from_fields::FromFields
        )]);
        quote! {
            impl #impl_generics ::bedrock_declaration::reading::from_fields::FromFields for #name #ty_generics #where_clause {
                fn read_fields(
                    fields: &mut ::bedrock_declaration::reading::fields::Fields<'_>,
                    context: &mut ::bedrock_declaration::Context,
                ) -> ::core::result::Result<::core::option::Option<Self>, ::bedrock_declaration::Failures> {
                    <#literal #ty_generics as ::bedrock_declaration::reading::from_fields::FromFields>::read_fields(fields, context)
                        .map(|value| value.map(Self::Literal))
                }
            }
        }
    });
    let augmentable = addition.map(|addition| {
        quote! {
            impl #impl_generics ::bedrock_declaration::augment::augmentable::Augmentable for #name #ty_generics #definition_where {
                type Addition = #addition;
            }
        }
    });
    let declaration = options.file.as_ref().map(|file| {
        quote! {
            impl #impl_generics ::bedrock_declaration::reading::file::declaration::Declaration for #name #ty_generics #from_yaml_where {
                const FILE: &'static str = #file;
            }
        }
    });
    quote! {
        #(#attributes)*
        #[derive(Debug, ::derive_visitor::Drive)]
        #visibility enum #name #generics #definition_where {
            Literal(#literal #ty_generics),
            Reference(::bedrock_declaration::reference::Reference<#name #ty_generics>),
        }

        impl #impl_generics ::bedrock_declaration::reading::from_yaml::FromYaml for #name #ty_generics #from_yaml_where {
            fn read_yaml(
                yaml: &::bedrock_declaration::saphyr::MarkedYamlOwned,
                context: &mut ::bedrock_declaration::Context,
            ) -> ::core::result::Result<Self, ::bedrock_declaration::Failures> {
                #reference_branch
                #name_branch
                <#literal #ty_generics as ::bedrock_declaration::reading::from_yaml::FromYaml>::read_yaml(yaml, context)
                    .map(Self::Literal)
            }
        }

        impl #impl_generics ::bedrock_declaration::reference::referable::Referable for #name #ty_generics #definition_where {
            fn path(&self) -> ::core::option::Option<&::bedrock_declaration::reference::path::Path> {
                match self {
                    Self::Literal(_) => ::core::option::Option::None,
                    Self::Reference(reference) => ::core::option::Option::Some(reference.path()),
                }
            }
        }

        #fields_impl
        #augmentable
        #declaration
    }
}
