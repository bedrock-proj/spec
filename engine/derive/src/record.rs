use proc_macro2::TokenStream as Tokens;
use quote::quote;
use syn::{Error, Ident, ItemStruct, LitStr, Result, Type, WherePredicate, parse_quote};

use crate::field::{self, Base, Field, Source};
use crate::names::Names;
use crate::outer::{Reads, outer};

/// How one record reads its fields: the reads, and the bounds they need.
#[derive(Default)]
struct FieldReads {
    reads: Vec<Tokens>,
    predicates: Vec<WherePredicate>,
}

pub fn expand(item: ItemStruct, scalar: bool) -> Result<Tokens> {
    let names = Names::new(&item.vis, &item.ident, &item.generics, item.attrs)?;
    if names.options.tag.is_some() {
        return Err(Error::new_spanned(&item.ident, "`tag` is for an enum"));
    }
    let fields = field::fields(item.fields, scalar)?;
    let Names {
        visibility,
        literal,
        addition,
        generics,
        ..
    } = &names;
    let (impl_generics, ty_generics, _) = generics.split_for_impl();
    let definition_where = &generics.where_clause;
    let body_fields = fields.iter().map(
        |Field {
             attributes,
             visibility,
             name,
             ty,
             ..
         }| quote!(#(#attributes)* #visibility #name: #ty),
    );
    let Parameters {
        field: parameters_field,
        getter: parameters_getter,
        value: parameters_value,
    } = Parameters::new(&names, &fields);
    let body = quote! {
        #[derive(Debug, ::derive_visitor::Drive, ::derive_getters::Getters)]
        #visibility struct #literal #generics #definition_where {
            #(#body_fields,)*
            #parameters_getter
            #parameters_field
        }
    };
    if scalar {
        let reads = Reads {
            references: true,
            names: false,
            fields: false,
        };
        let outer = outer(&names, &reads, None);
        return Ok(quote!(#outer #body));
    }

    let (literal_reads, addition_reads, shorthand_predicates) = field_reads(&names, &fields)?;
    let addition_fields = fields.iter().map(|Field { name, ty, .. }| {
        quote!(#name: ::core::option::Option<<#ty as ::bedrock_declaration::augment::augmentable::Augmentable>::Addition>)
    });
    let field_names: Vec<&Ident> = fields.iter().map(|field| &field.name).collect();
    let outer = outer(
        &names,
        &Reads {
            references: !names.options.shorthand,
            names: true,
            fields: true,
        },
        Some(quote!(#addition #ty_generics)),
    );
    let shorthand = names.options.shorthand.then_some(shorthand_predicates);
    let literal_impls = record_impls(
        &names,
        literal,
        &field_names,
        &parameters_value,
        literal_reads,
        shorthand,
    );
    let addition_impls = record_impls(
        &names,
        addition,
        &field_names,
        &parameters_value,
        addition_reads,
        None,
    );
    Ok(quote! {
        #outer
        #body
        #literal_impls

        #[derive(Debug, ::derive_visitor::Drive)]
        #visibility struct #addition #generics #definition_where {
            #(#addition_fields,)*
            #parameters_field
        }

        #addition_impls

        impl #impl_generics ::bedrock_declaration::augment::augmentable::Augmentable for #addition #ty_generics #definition_where {
            type Addition = ::bedrock_declaration::augment::nothing::Nothing;
        }
    })
}

/// A type parameter no field names, such as the table a table field belongs to, kept by a field of
/// no size: the field, the attribute that keeps it out of the getters, and its value.
struct Parameters {
    field: Tokens,
    getter: Tokens,
    value: Tokens,
}

impl Parameters {
    fn new(names: &Names, fields: &[Field]) -> Self {
        let unused = names.unused_parameters(fields.iter().map(|field| &field.ty));
        if unused.is_empty() {
            return Self {
                field: quote!(),
                getter: quote!(),
                value: quote!(),
            };
        }
        Self {
            field: quote! {
                #[drive(skip)]
                __parameters: ::core::marker::PhantomData<fn() -> (#(#unused,)*)>,
            },
            getter: quote!(#[getter(skip)]),
            value: quote!(__parameters: ::core::marker::PhantomData,),
        }
    }
}

/// The reads of the literal's fields, of the addition's, and the bounds a shorthand reading needs.
fn field_reads(
    names: &Names,
    fields: &[Field],
) -> Result<(FieldReads, FieldReads, Vec<WherePredicate>)> {
    let mut literal_reads = FieldReads::default();
    let mut addition_reads = FieldReads::default();
    let mut shorthand_predicates: Vec<WherePredicate> = Vec::new();
    for Field {
        name, ty, source, ..
    } in fields
    {
        let addition_ty: Type = parse_quote!(
            ::core::option::Option<<#ty as ::bedrock_declaration::augment::augmentable::Augmentable>::Addition>
        );
        let source = source
            .as_ref()
            .ok_or_else(|| Error::new_spanned(name, "a record field needs a source"))?;
        let base = base(fields, source)?;
        literal_reads.push(name, ty, source, base);
        addition_reads.push(name, &addition_ty, source, None);
        if names.options.shorthand {
            shorthand_predicates
                .push(parse_quote!(#ty: ::bedrock_declaration::reading::from_yaml::FromYaml));
        }
    }
    Ok((literal_reads, addition_reads, shorthand_predicates))
}

/// Where a key's names are looked up.
#[derive(Clone, Copy)]
enum Lookup<'f> {
    /// An earlier field, and its type.
    Field(&'f Ident, &'f Type),
    /// The declaration at a path.
    Path(&'f LitStr),
}

/// Where a key's names are looked up, if not where the name is written.
fn base<'f>(fields: &'f [Field], source: &'f Source) -> Result<Option<Lookup<'f>>> {
    let Source::Key {
        base: Some(base), ..
    } = source
    else {
        return Ok(None);
    };
    match base {
        Base::Path(path) => Ok(Some(Lookup::Path(path))),
        Base::Field(base) => {
            let field = fields
                .iter()
                .find(|field| field.name == *base)
                .ok_or_else(|| Error::new_spanned(base, "`base` names a field before this one"))?;
            Ok(Some(Lookup::Field(base, &field.ty)))
        }
    }
}

impl FieldReads {
    fn push(&mut self, name: &Ident, ty: &Type, source: &Source, base: Option<Lookup<'_>>) {
        let place = quote!(&__context.place(__fields.record()));
        let (read, bound) = match source {
            Source::Key { key, .. } => (
                quote!(__fields.read::<#ty>(#key, __context)),
                quote!(::bedrock_declaration::reading::from_key::FromKey),
            ),
            Source::Flatten => (
                quote!(<#ty as ::bedrock_declaration::reading::from_fields::FromFields>::read_required(__fields, __context)),
                quote!(::bedrock_declaration::reading::from_fields::FromFields),
            ),
            Source::Part { directory, file } => (
                quote! {
                    <#ty as ::bedrock_declaration::reading::file::from_file::FromFile>::read_file(
                        &__context.directory().join(#directory).join(#file),
                        #place,
                    )
                },
                quote!(::bedrock_declaration::reading::file::from_file::FromFile),
            ),
            Source::KeyOrPart {
                key,
                directory,
                file,
            } => (
                quote! {{
                    let __path = __context.directory().join(#directory).join(#file);
                    match (__fields.peek(#key), __path.is_file()) {
                        (::core::option::Option::Some(__key), true) => {
                            __fields.take(#key);
                            ::core::result::Result::Err(
                                ::bedrock_declaration::Failure::at(
                                    __key,
                                    __context,
                                    ::bedrock_declaration::failure::kind::Kind::KeyAndFile(#key),
                                )
                                .into(),
                            )
                        }
                        (::core::option::Option::None, true) => {
                            <#ty as ::bedrock_declaration::reading::file::from_file::FromFile>::read_file(&__path, #place)
                        }
                        _ => __fields.read::<#ty>(#key, __context),
                    }
                }},
                quote!(
                    ::bedrock_declaration::reading::from_key::FromKey
                        + ::bedrock_declaration::reading::file::from_file::FromFile
                ),
            ),
            Source::List { directory, list } => (
                quote! {
                    <#ty as ::bedrock_declaration::reading::file::from_directory::FromDirectory>::read_directory(
                        &__context.directory().join(#directory),
                        #list,
                        #place,
                    )
                },
                quote!(::bedrock_declaration::reading::file::from_directory::FromDirectory),
            ),
        };
        let base = match base {
            Some(Lookup::Field(base, base_ty)) => {
                self.predicates.push(
                    parse_quote!(#base_ty: ::bedrock_declaration::reference::referable::Referable),
                );
                Some(quote! {
                    #base
                        .as_ref()
                        .and_then(::bedrock_declaration::reference::referable::Referable::path)
                        .cloned()
                })
            }
            Some(Lookup::Path(path)) => {
                Some(quote!(::bedrock_declaration::reference::path::Path::parse(#path)))
            }
            None => None,
        };
        if let Some(base) = base {
            self.reads.push(quote! {
                let #name = {
                    let __replaced = __context.replace_base(#base);
                    let #name = __failures.keep(#read);
                    __context.replace_base(__replaced);
                    #name
                };
            });
        } else {
            self.reads.push(quote!(let #name = __failures.keep(#read);));
        }
        self.predicates.push(parse_quote!(#ty: #bound));
    }
}

/// `FromFields` and `FromYaml` for the record `ty` of the names, from its field reads.
fn record_impls(
    names: &Names,
    ty: &Ident,
    field_names: &[&Ident],
    parameters: &Tokens,
    field_reads: FieldReads,
    shorthand: Option<Vec<WherePredicate>>,
) -> Tokens {
    let (impl_generics, ty_generics, _) = names.generics.split_for_impl();
    let FieldReads { reads, predicates } = field_reads;
    let fields_where = names.where_with(predicates);
    let mut record_predicates: Vec<WherePredicate> = vec![parse_quote!(
        #ty #ty_generics: ::bedrock_declaration::reading::from_fields::FromFields
    )];
    let read_yaml = if let Some(shorthand_predicates) = shorthand {
        record_predicates.extend(shorthand_predicates);
        quote! {
            if context.mapping(yaml).is_ok() {
                return ::bedrock_declaration::reading::fields::Fields::read_record(yaml, context);
            }
            let mut __failures = ::bedrock_declaration::Failures::default();
            #(let #field_names = __failures.keep(::bedrock_declaration::reading::from_yaml::FromYaml::read_yaml(yaml, context));)*
            let (#(::core::option::Option::Some(#field_names),)*) = (#(#field_names,)*) else {
                return ::core::result::Result::Err(__failures);
            };
            ::core::result::Result::Ok(Self { #(#field_names,)* #parameters })
        }
    } else {
        quote!(::bedrock_declaration::reading::fields::Fields::read_record(
            yaml, context
        ))
    };
    let record_where = names.where_with(record_predicates);
    quote! {
        impl #impl_generics ::bedrock_declaration::reading::from_fields::FromFields for #ty #ty_generics #fields_where {
            fn read_fields(
                __fields: &mut ::bedrock_declaration::reading::fields::Fields<'_>,
                __context: &mut ::bedrock_declaration::Context,
            ) -> ::core::result::Result<::core::option::Option<Self>, ::bedrock_declaration::Failures> {
                let mut __failures = ::bedrock_declaration::Failures::default();
                #(#reads)*
                let (#(::core::option::Option::Some(#field_names),)*) = (#(#field_names,)*) else {
                    return ::core::result::Result::Err(__failures);
                };
                ::core::result::Result::Ok(::core::option::Option::Some(Self { #(#field_names,)* #parameters }))
            }
        }

        impl #impl_generics ::bedrock_declaration::reading::from_yaml::FromYaml for #ty #ty_generics #record_where {
            fn read_yaml(
                yaml: &::bedrock_declaration::saphyr::MarkedYamlOwned,
                context: &mut ::bedrock_declaration::Context,
            ) -> ::core::result::Result<Self, ::bedrock_declaration::Failures> {
                #read_yaml
            }
        }
    }
}
