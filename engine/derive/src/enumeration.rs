use proc_macro2::{Literal, TokenStream as Tokens};
use quote::quote;
use syn::{Error, Ident, ItemEnum, LitStr, Result, Type, WherePredicate, parse_quote};

use crate::children;
use crate::located;
use crate::names::Names;
use crate::outer::{Reads, outer};
use crate::references;
use crate::repeats;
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

pub fn expand(item: ItemEnum, referable: bool) -> Result<Tokens> {
    let variants = variants(&item)?;
    let names = Names::new(
        &item.vis,
        &item.ident,
        &item.generics,
        item.attrs,
        referable,
    )?;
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
                || {
                    let place = located::place_type();
                    quote!(#(#attributes)* #name(#place))
                },
                |record| quote!(#(#attributes)* #name(#record)),
            )
        },
    );
    let literal_attributes = names.literal_attributes();
    let body = quote! {
        #(#literal_attributes)*
        #[derive(Debug)]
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
        names: matches!(union, Union::Tag(_)),
        fields: matches!(union, Union::Tag(_)),
    };
    let outer = outer(&names, &reads, Some(addition));
    let walk = variant_walks(&names, &variants, false);
    let located = variant_located(&names, &variants, false);
    let repeats = variant_repeats(&names, &variants, &union);
    let impls = match union {
        Union::Tag(tag) => tag_impls(&names, &variants, other, tag),
        Union::Key => {
            let reads = key_impls(&names, &variants, other);
            let addition = key_addition(&names, &variants, other);
            quote!(#reads #addition)
        }
        Union::Word => word_impls(&names, &variants, other),
    };
    Ok(quote!(#outer #body #walk #located #repeats #impls))
}

/// `Repeats` for the literal enum (0092). A word, and a tag both write, are values: written twice
/// when both write them. A union told apart by a key compares the records of one branch; two
/// branches hold records of two types, and compare nothing.
fn variant_repeats(names: &Names, variants: &[Variant], union: &Union) -> Tokens {
    if !matches!(union, Union::Key) {
        return repeats::implement(names, &names.literal, Vec::new(), &repeats::find_value());
    }
    let mut arms = Vec::new();
    let mut predicates = Vec::new();
    for Variant { name, record, .. } in variants {
        let Some(record) = record else { continue };
        let compare = repeats::compare(&quote!(__later), &quote!(__earlier));
        arms.push(quote!((Self::#name(__later), Self::#name(__earlier)) => { #compare }));
        predicates.push(repeats::repeats(record));
    }
    let body = quote! {
        #[allow(unreachable_patterns, reason = "a union of one branch has no other")]
        match (self, __earlier) {
            #(#arms)*
            _ => {}
        }
    };
    repeats::implement(names, &names.literal, predicates, &body)
}

/// The arms of a walk over the variants that hold a record, and the predicates they need. The
/// arm of a variant binds its record, or its record's addition, as `__item`. A word variant, which
/// holds only its place, has an arm only in the literal enum, and walks nothing. Each walk states
/// what it does with `__item` and what it needs of its type.
fn variant_arms(
    variants: &[Variant],
    addition: bool,
    statement: impl Fn(&Tokens) -> Tokens,
    predicate: impl Fn(&Type) -> WherePredicate,
) -> (Vec<Tokens>, Vec<WherePredicate>) {
    let mut arms = Vec::new();
    let mut predicates = Vec::new();
    for Variant { name, record, .. } in variants {
        let Some(record) = record else {
            if !addition {
                arms.push(quote!(Self::#name(_) => {}));
            }
            continue;
        };
        let walked = statement(&quote!(__item));
        arms.push(quote!(Self::#name(__item) => { #walked }));
        predicates.push(predicate(&if addition {
            children::addition_type(record)
        } else {
            record.clone()
        }));
    }
    (arms, predicates)
}

/// Both walks of the literal enum, or of a union's addition: the record of each variant, or its
/// addition, is walked.
fn variant_walks(names: &Names, variants: &[Variant], addition: bool) -> Tokens {
    let ty = if addition {
        &names.addition
    } else {
        &names.literal
    };
    let (arms, predicates) = variant_arms(
        variants,
        addition,
        |item| children::walk(item, &quote!(__at)),
        children::walks,
    );
    let children = children::implement(names, ty, predicates, &quote!(match self { #(#arms)* }));
    let (arms, predicates) = variant_arms(variants, addition, references::walk, references::walks);
    let references =
        references::implement(names, ty, predicates, &quote!(match self { #(#arms)* }));
    quote!(#children #references)
}

/// `Located` for the literal enum, or for a union's addition: a word variant holds its place, a
/// variant that holds a record has its record's place, or its addition's.
fn variant_located(names: &Names, variants: &[Variant], addition: bool) -> Tokens {
    let ty = if addition {
        &names.addition
    } else {
        &names.literal
    };
    let mut arms = Vec::new();
    let mut predicates = Vec::new();
    for Variant { name, record, .. } in variants {
        match record {
            Some(record) => {
                let place = located::place_of(&quote!(__item));
                arms.push(quote!(Self::#name(__item) => #place));
                predicates.push(located::located(&if addition {
                    children::addition_type(record)
                } else {
                    record.clone()
                }));
            }
            None if !addition => arms.push(quote!(Self::#name(__place) => __place)),
            None => {}
        }
    }
    located::implement(names, ty, predicates, &quote!(match self { #(#arms,)* }))
}

fn union<'v>(names: &'v Names, variants: &[Variant]) -> Result<Union<'v>> {
    let keys = variants
        .iter()
        .any(|variant| matches!(variant.choice, Choice::Key(_)));
    let words = variants
        .iter()
        .any(|variant| matches!(variant.choice, Choice::Word(_)));
    if variants
        .iter()
        .any(|variant| matches!(variant.choice, Choice::Reference))
        && (names.options.tag.is_some() || keys)
    {
        return Err(Error::new_spanned(
            &names.name,
            "a `!ref` chooses a variant of an enum chosen by a word",
        ));
    }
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
    required: &Tokens,
) -> Tokens {
    let Names {
        literal, generics, ..
    } = names;
    let (impl_generics, ty_generics, _) = generics.split_for_impl();
    let (where_clause, check) = names.where_with(predicates);
    quote! {
        #check

        impl #impl_generics ::bedrock_declaration::reading::from_yaml::FromYaml for #literal #ty_generics #where_clause {
            fn read_yaml(
                #node: &::bedrock_declaration::saphyr::MarkedYamlOwned,
                __context: &mut ::bedrock_declaration::Context,
            ) -> ::core::result::Result<Self, ::bedrock_declaration::Failures> {
                #body
            }

            #required
        }
    }
}

/// A word enum: a scalar names its variant; what names none goes to the other variant.
fn word_impls(names: &Names, variants: &[Variant], other: Option<(&Ident, &Type)>) -> Tokens {
    let node: Ident = parse_quote!(__word);
    let arms = variants
        .iter()
        .filter_map(|Variant { name, choice, .. }| match choice {
            Choice::Word(word) => Some(quote! {
                #word => return ::core::result::Result::Ok(Self::#name(__context.place(__word)))
            }),
            _ => None,
        });
    let unknown_word = failure(&node, &quote!(Word(__text.to_owned())));
    let mut predicates = Vec::new();
    let references = variants
        .iter()
        .filter_map(|Variant { name, choice, .. }| match choice {
            Choice::Reference => Some(quote! {
                if let ::core::option::Option::Some(reference) =
                    ::bedrock_declaration::reference::Reference::read_tagged(__word, __context)
                {
                    return reference.map(Self::#name);
                }
            }),
            _ => None,
        });
    let body = if let Some((other, record)) = other {
        predicates.push(parse_quote!(#record: ::bedrock_declaration::reading::from_yaml::FromYaml));
        quote! {
            #(#references)*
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
            #(#references)*
            let (__text, _) = __context.untagged_scalar(__word)?;
            match __text {
                #(#arms,)*
                _ => #unknown_word,
            }
        }
    };
    read_yaml_impl(names, predicates, &node, &body, &quote!())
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
    let required = key_required(variants, other);
    read_yaml_impl(names, predicates, &node, &body, &required)
}

/// Whether a mapping writes every key of the branch its key chooses (0092); what chooses no
/// branch, or several, is left to reading.
fn key_required(variants: &[Variant], other: Option<(&Ident, &Type)>) -> Tokens {
    let mut keys = Vec::new();
    let mut arms = Vec::new();
    for Variant { choice, record, .. } in variants {
        if let (Choice::Key(key), Some(record)) = (choice, record) {
            let index = Literal::usize_unsuffixed(keys.len());
            keys.push(key);
            arms.push(quote! {
                ::core::result::Result::Ok(::core::option::Option::Some(#index)) =>
                    <#record as ::bedrock_declaration::reading::from_yaml::FromYaml>::writes_required(yaml, __context)
            });
        }
    }
    let unmarked = other.map_or_else(
        || quote!(true),
        |(_, record)| quote!(<#record as ::bedrock_declaration::reading::from_yaml::FromYaml>::writes_required(yaml, __context)),
    );
    quote! {
        fn writes_required(
            yaml: &::bedrock_declaration::saphyr::MarkedYamlOwned,
            __context: &::bedrock_declaration::Context,
        ) -> bool {
            match ::bedrock_declaration::reading::fields::Fields::find_marking_key(yaml, __context, &[#(#keys),*]) {
                #(#arms,)*
                ::core::result::Result::Ok(::core::option::Option::None) => #unmarked,
                _ => true,
            }
        }
    }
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
                || quote!(::core::result::Result::Ok(::core::option::Option::Some(Self::#name(__context.place(__word))))),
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
    let (fields_where, fields_check) = names.where_with(predicates);
    let (record_where, record_check) = names.where_with(vec![parse_quote!(
        #literal #ty_generics: ::bedrock_declaration::reading::from_fields::FromFields
    )]);
    let required = tag_required(variants, other, tag);
    quote! {
        #fields_check
        #record_check

        impl #impl_generics ::bedrock_declaration::reading::from_fields::FromFields for #literal #ty_generics #fields_where {
            #required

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

            fn writes_required(
                yaml: &::bedrock_declaration::saphyr::MarkedYamlOwned,
                context: &::bedrock_declaration::Context,
            ) -> bool {
                // What is no mapping of keys is left to reading.
                ::bedrock_declaration::reading::fields::Fields::new(yaml, context).map_or(true, |__fields| {
                    <Self as ::bedrock_declaration::reading::from_fields::FromFields>::writes_required(&__fields, context)
                })
            }
        }
    }
}

/// Whether the fields write the tag and every key of the branch its word chooses (0092). Without
/// the tag they write the other branch's keys, if there is one; a word no branch takes is left to
/// reading.
fn tag_required(variants: &[Variant], other: Option<(&Ident, &Type)>, tag: &LitStr) -> Tokens {
    let arms = variants.iter().filter_map(|Variant { choice, record, .. }| {
        let Choice::Word(word) = choice else {
            return None;
        };
        let required = record.as_ref().map_or_else(
            || quote!(true),
            |record| quote!(<#record as ::bedrock_declaration::reading::from_fields::FromFields>::writes_required(__fields, __context)),
        );
        Some(quote!(#word => #required))
    });
    let (missing, unknown) = other.map_or_else(
        || (quote!(false), quote!(true)),
        |(_, record)| {
            let required = quote!(<#record as ::bedrock_declaration::reading::from_fields::FromFields>::writes_required(__fields, __context));
            (required.clone(), required)
        },
    );
    quote! {
        fn writes_required(
            __fields: &::bedrock_declaration::reading::fields::Fields<'_>,
            __context: &::bedrock_declaration::Context,
        ) -> bool {
            let ::core::option::Option::Some(__word) = __fields.peek(#tag) else {
                return #missing;
            };
            let ::core::result::Result::Ok((__text, _)) = __context.untagged_scalar(__word) else {
                return true;
            };
            match __text {
                #(#arms,)*
                _ => #unknown,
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
    let (fields_where, fields_check) = names.where_with(predicates);
    let (record_where, record_check) = names.where_with(vec![parse_quote!(
        #addition #ty_generics: ::bedrock_declaration::reading::from_fields::FromFields
    )]);
    let keyed = key_addition_keyed(names, variants);
    let walk = variant_walks(names, variants, true);
    let located = variant_located(names, variants, true);
    quote! {
        #walk
        #located
        #fields_check
        #record_check

        #[derive(Debug)]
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
            type AdditionField = ::core::option::Option<::bedrock_declaration::augment::nothing::Nothing>;
        }

        #keyed
    }
}

/// `Keyed` for a union's addition: the key of the branch's addition (0071).
fn key_addition_keyed(names: &Names, variants: &[Variant]) -> Tokens {
    let Names {
        addition, generics, ..
    } = names;
    let (impl_generics, ty_generics, _) = generics.split_for_impl();
    let mut branches = Vec::new();
    let mut predicates: Vec<WherePredicate> = Vec::new();
    for Variant { name, record, .. } in variants {
        let Some(record) = record else { continue };
        branches.push(name);
        predicates.push(parse_quote!(
            <#record as ::bedrock_declaration::augment::augmentable::Augmentable>::Addition:
                ::bedrock_declaration::augment::keyed::Keyed
        ));
    }
    let (where_clause, check) = names.where_with(predicates);
    quote! {
        #check

        impl #impl_generics ::bedrock_declaration::augment::keyed::Keyed for #addition #ty_generics #where_clause {
            fn key(&self) -> ::core::option::Option<&::bedrock_declaration::value::name::Name> {
                match self {
                    #(Self::#branches(__addition) => ::bedrock_declaration::augment::keyed::Keyed::key(__addition),)*
                }
            }
        }
    }
}
