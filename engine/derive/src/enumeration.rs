use proc_macro2::{Literal, TokenStream as Tokens};
use quote::quote;
use syn::{Error, Ident, ItemEnum, LitStr, Result, Type, WherePredicate, parse_quote};

use crate::names::Names;
use crate::outer::{Reads, outer};
use crate::variant::{Choice, Variant, variants};

/// How an enum's variants are chosen.
enum Union<'v> {
    /// The word of the type's tag key (0038, 0062).
    Tag(&'v LitStr),
    /// A key the mapping writes (0038).
    Key,
    /// The scalar's word.
    Word,
}

pub fn expand(item: ItemEnum) -> Result<Tokens> {
    let variants = variants(&item)?;
    let names = Names::new(&item.vis, &item.ident, &item.generics, item.attrs)?;
    if names.options.shorthand {
        return Err(Error::new_spanned(
            &names.name,
            "`shorthand` is for a struct",
        ));
    }
    let union = union(&names, &variants)?;
    let other = other(&names, &variants)?;
    let Names {
        visibility,
        literal,
        generics,
        ..
    } = &names;
    let definition_where = &generics.where_clause;
    let body_variants = variants.iter().map(
        |Variant {
             attributes,
             name,
             record,
             ..
         }| {
            record.as_ref().map_or_else(
                || quote!(#(#attributes)* #name),
                |record| quote!(#(#attributes)* #name(#record)),
            )
        },
    );
    let body = quote! {
        #[derive(Debug, ::derive_visitor::Drive)]
        #visibility enum #literal #generics #definition_where {
            #(#body_variants,)*
        }
    };
    let addition = if matches!(union, Union::Key) {
        let addition = &names.addition;
        let (_, ty_generics, _) = generics.split_for_impl();
        quote!(#addition #ty_generics)
    } else {
        quote!(::bedrock_declaration::augment::nothing::Nothing)
    };
    let reads = Reads {
        references: true,
        names: matches!(union, Union::Tag(_)),
        fields: matches!(union, Union::Tag(_)),
    };
    let outer = outer(&names, &reads, Some(addition));
    let impls = match union {
        Union::Tag(tag) => tag_impls(&names, &variants, other, tag),
        Union::Key => {
            let reads = key_impls(&names, &variants, other);
            let addition = key_addition(&names, &variants, other);
            quote!(#reads #addition)
        }
        Union::Word => word_impls(&names, &variants, other),
    };
    Ok(quote!(#outer #body #impls))
}

fn union<'v>(names: &'v Names, variants: &[Variant]) -> Result<Union<'v>> {
    let keys = variants
        .iter()
        .any(|variant| matches!(variant.choice, Choice::Key(_)));
    let words = variants
        .iter()
        .any(|variant| matches!(variant.choice, Choice::Word(_)));
    match (&names.options.tag, keys, words) {
        (Some(_), true, _) | (None, true, true) => Err(Error::new_spanned(
            &names.name,
            "an enum is chosen by a tag word, by a key or by a word, one of them",
        )),
        (Some(tag), false, _) => Ok(Union::Tag(tag)),
        (None, true, false) => Ok(Union::Key),
        (None, false, true) => Ok(Union::Word),
        (None, false, false) => Err(Error::new_spanned(
            &names.name,
            "no variant says what chooses it; a place that takes any of several types takes a reference to a trait they implement",
        )),
    }
}

/// The variant that takes what no other one takes: its name and record.
fn other<'v>(names: &Names, variants: &'v [Variant]) -> Result<Option<(&'v Ident, &'v Type)>> {
    let mut others =
        variants
            .iter()
            .filter_map(|variant| match (&variant.choice, &variant.record) {
                (Choice::Other, Some(record)) => Some((&variant.name, record)),
                _ => None,
            });
    let other = others.next();
    if others.next().is_some() {
        return Err(Error::new_spanned(
            &names.name,
            "one variant at most takes what no other one takes",
        ));
    }
    Ok(other)
}

fn failure(node: &Ident, kind: &Tokens) -> Tokens {
    quote! {
        ::core::result::Result::Err(
            ::bedrock_declaration::Failure::at(
                #node,
                __context,
                ::bedrock_declaration::failure::kind::Kind::#kind,
            )
            .into(),
        )
    }
}

fn read_yaml_impl(
    names: &Names,
    predicates: Vec<WherePredicate>,
    node: &Ident,
    body: &Tokens,
) -> Tokens {
    let Names {
        literal, generics, ..
    } = names;
    let (impl_generics, ty_generics, _) = generics.split_for_impl();
    let where_clause = names.where_with(predicates);
    quote! {
        impl #impl_generics ::bedrock_declaration::reading::from_yaml::FromYaml for #literal #ty_generics #where_clause {
            fn read_yaml(
                #node: &::bedrock_declaration::saphyr::MarkedYamlOwned,
                __context: &mut ::bedrock_declaration::Context,
            ) -> ::core::result::Result<Self, ::bedrock_declaration::Failures> {
                #body
            }
        }
    }
}

/// A word enum: a scalar names its variant; what names none goes to the other variant.
fn word_impls(names: &Names, variants: &[Variant], other: Option<(&Ident, &Type)>) -> Tokens {
    let node: Ident = parse_quote!(__word);
    let arms = variants
        .iter()
        .filter_map(|Variant { name, choice, .. }| match choice {
            Choice::Word(word) => {
                Some(quote!(#word => return ::core::result::Result::Ok(Self::#name)))
            }
            _ => None,
        });
    let unknown_word = failure(&node, &quote!(Word(__text.to_owned())));
    let mut predicates = Vec::new();
    let body = if let Some((other, record)) = other {
        predicates.push(parse_quote!(#record: ::bedrock_declaration::reading::from_yaml::FromYaml));
        quote! {
            if let ::core::result::Result::Ok((__text, _)) = __context.untagged_scalar(__word) {
                match __text {
                    #(#arms,)*
                    _ => {}
                }
            }
            <#record as ::bedrock_declaration::reading::from_yaml::FromYaml>::read_yaml(__word, __context).map(Self::#other)
        }
    } else {
        quote! {
            let (__text, _) = __context.untagged_scalar(__word)?;
            match __text {
                #(#arms,)*
                _ => #unknown_word,
            }
        }
    };
    read_yaml_impl(names, predicates, &node, &body)
}

/// A union told apart by a key: the one marking key the mapping writes chooses; none takes the other variant.
fn key_impls(names: &Names, variants: &[Variant], other: Option<(&Ident, &Type)>) -> Tokens {
    let node: Ident = parse_quote!(yaml);
    let mut predicates: Vec<WherePredicate> = Vec::new();
    let mut keys = Vec::new();
    let mut arms = Vec::new();
    for Variant {
        name,
        choice,
        record,
        ..
    } in variants
    {
        if let (Choice::Key(key), Some(record)) = (choice, record) {
            let index = Literal::usize_unsuffixed(keys.len());
            keys.push(key);
            predicates
                .push(parse_quote!(#record: ::bedrock_declaration::reading::from_yaml::FromYaml));
            arms.push(quote! {
                ::core::option::Option::Some(#index) =>
                    <#record as ::bedrock_declaration::reading::from_yaml::FromYaml>::read_yaml(yaml, __context).map(Self::#name)
            });
        }
    }
    let unmarked = if let Some((other, record)) = other {
        predicates.push(parse_quote!(#record: ::bedrock_declaration::reading::from_yaml::FromYaml));
        quote!(<#record as ::bedrock_declaration::reading::from_yaml::FromYaml>::read_yaml(yaml, __context).map(Self::#other))
    } else {
        failure(&node, &quote!(NoBranch))
    };
    let body = quote! {
        match ::bedrock_declaration::reading::fields::Fields::find_marking_key(yaml, __context, &[#(#keys),*])? {
            #(#arms,)*
            _ => #unmarked,
        }
    };
    read_yaml_impl(names, predicates, &node, &body)
}

/// A tag enum: the word of the key `tag` chooses the variant, whose record reads the other keys;
/// a word that is none of its own goes to the other variant.
fn tag_impls(
    names: &Names,
    variants: &[Variant],
    other: Option<(&Ident, &Type)>,
    tag: &LitStr,
) -> Tokens {
    let Names {
        literal, generics, ..
    } = names;
    let (impl_generics, ty_generics, _) = generics.split_for_impl();
    let mut predicates: Vec<WherePredicate> = Vec::new();
    let arms: Vec<Tokens> = variants
        .iter()
        .filter_map(|Variant { name, choice, record, .. }| {
            let Choice::Word(word) = choice else {
                return None;
            };
            let read = record.as_ref().map_or_else(
                || quote!(::core::result::Result::Ok(::core::option::Option::Some(Self::#name))),
                |record| {
                    predicates.push(parse_quote!(#record: ::bedrock_declaration::reading::from_fields::FromFields));
                    quote! {
                        <#record as ::bedrock_declaration::reading::from_fields::FromFields>::read_required(__fields, __context)
                            .map(|record| ::core::option::Option::Some(Self::#name(record)))
                    }
                },
            );
            Some(quote!(#word => { __fields.take(#tag); #read }))
        })
        .collect();
    let node: Ident = parse_quote!(__word);
    let (missing, unknown) = if let Some((other, record)) = other {
        predicates
            .push(parse_quote!(#record: ::bedrock_declaration::reading::from_fields::FromFields));
        let read = quote! {
            <#record as ::bedrock_declaration::reading::from_fields::FromFields>::read_fields(__fields, __context)
                .map(|record| record.map(Self::#other))
        };
        (read.clone(), read)
    } else {
        (
            quote!(::core::result::Result::Ok(::core::option::Option::None)),
            {
                let failure = failure(&node, &quote!(Word(__text.to_owned())));
                quote!({ __fields.take(#tag); #failure })
            },
        )
    };
    let fields_where = names.where_with(predicates);
    let record_where = names.where_with(vec![parse_quote!(
        #literal #ty_generics: ::bedrock_declaration::reading::from_fields::FromFields
    )]);
    quote! {
        impl #impl_generics ::bedrock_declaration::reading::from_fields::FromFields for #literal #ty_generics #fields_where {
            fn read_fields(
                __fields: &mut ::bedrock_declaration::reading::fields::Fields<'_>,
                __context: &mut ::bedrock_declaration::Context,
            ) -> ::core::result::Result<::core::option::Option<Self>, ::bedrock_declaration::Failures> {
                let ::core::option::Option::Some(__word) = __fields.peek(#tag) else {
                    return #missing;
                };
                let (__text, _) = __context.untagged_scalar(__word)?;
                match __text {
                    #(#arms,)*
                    _ => #unknown,
                }
            }
        }

        impl #impl_generics ::bedrock_declaration::reading::from_yaml::FromYaml for #literal #ty_generics #record_where {
            fn read_yaml(
                yaml: &::bedrock_declaration::saphyr::MarkedYamlOwned,
                context: &mut ::bedrock_declaration::Context,
            ) -> ::core::result::Result<Self, ::bedrock_declaration::Failures> {
                ::bedrock_declaration::reading::fields::Fields::read_tagged_record(yaml, context, #tag)
            }
        }
    }
}

/// The addition of a union told apart by a key: the addition of the branch the same key chooses (0071).
fn key_addition(names: &Names, variants: &[Variant], other: Option<(&Ident, &Type)>) -> Tokens {
    let Names {
        visibility,
        addition,
        generics,
        ..
    } = names;
    let (impl_generics, ty_generics, _) = generics.split_for_impl();
    let definition_where = &generics.where_clause;
    let addition_of = |record: &Type| quote!(<#record as ::bedrock_declaration::augment::augmentable::Augmentable>::Addition);
    let mut predicates: Vec<WherePredicate> = Vec::new();
    let mut branches = Vec::new();
    let mut keys = Vec::new();
    let mut arms = Vec::new();
    for Variant {
        name,
        choice,
        record,
        ..
    } in variants
    {
        let Some(record) = record else { continue };
        let record_addition = addition_of(record);
        branches.push(quote!(#name(#record_addition)));
        if let Choice::Key(key) = choice {
            let index = Literal::usize_unsuffixed(keys.len());
            keys.push(key);
            predicates
                .push(parse_quote!(#record_addition: ::bedrock_declaration::reading::from_fields::FromFields));
            arms.push(quote! {
                [#index] => <#record_addition as ::bedrock_declaration::reading::from_fields::FromFields>::read_fields(__fields, __context)
                    .map(|addition| addition.map(Self::#name))
            });
        }
    }
    let unmarked = if let Some((other, record)) = other {
        let record_addition = addition_of(record);
        predicates.push(
            parse_quote!(#record_addition: ::bedrock_declaration::reading::from_fields::FromFields),
        );
        quote! {
            <#record_addition as ::bedrock_declaration::reading::from_fields::FromFields>::read_fields(__fields, __context)
                .map(|addition| addition.map(Self::#other))
        }
    } else {
        quote!(::core::result::Result::Ok(::core::option::Option::None))
    };
    let fields_where = names.where_with(predicates);
    let record_where = names.where_with(vec![parse_quote!(
        #addition #ty_generics: ::bedrock_declaration::reading::from_fields::FromFields
    )]);
    quote! {
        #[derive(Debug, ::derive_visitor::Drive)]
        #visibility enum #addition #generics #definition_where {
            #(#branches,)*
        }

        impl #impl_generics ::bedrock_declaration::reading::from_fields::FromFields for #addition #ty_generics #fields_where {
            fn read_fields(
                __fields: &mut ::bedrock_declaration::reading::fields::Fields<'_>,
                __context: &mut ::bedrock_declaration::Context,
            ) -> ::core::result::Result<::core::option::Option<Self>, ::bedrock_declaration::Failures> {
                const KEYS: &[&str] = &[#(#keys),*];
                let __chosen: ::std::vec::Vec<usize> =
                    (0..KEYS.len()).filter(|&index| __fields.has(KEYS[index])).collect();
                match __chosen.as_slice() {
                    [] => #unmarked,
                    #(#arms,)*
                    _ => ::core::result::Result::Err(
                        ::bedrock_declaration::Failure::at(
                            __fields.record(),
                            __context,
                            ::bedrock_declaration::failure::kind::Kind::Branches(
                                __chosen.iter().map(|&index| KEYS[index].to_owned()).collect(),
                            ),
                        )
                        .into(),
                    ),
                }
            }
        }

        impl #impl_generics ::bedrock_declaration::reading::from_yaml::FromYaml for #addition #ty_generics #record_where {
            fn read_yaml(
                yaml: &::bedrock_declaration::saphyr::MarkedYamlOwned,
                context: &mut ::bedrock_declaration::Context,
            ) -> ::core::result::Result<Self, ::bedrock_declaration::Failures> {
                ::bedrock_declaration::reading::fields::Fields::read_record(yaml, context)
            }
        }

        impl #impl_generics ::bedrock_declaration::augment::augmentable::Augmentable for #addition #ty_generics #definition_where {
            type Addition = ::bedrock_declaration::augment::nothing::Nothing;
        }
    }
}
