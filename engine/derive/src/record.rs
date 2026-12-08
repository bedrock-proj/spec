use proc_macro2::TokenStream as Tokens;
use quote::quote;
use syn::{Error, Ident, ItemStruct, LitStr, Result, Type, WherePredicate, parse_quote};

use crate::children;
use crate::field::{self, Base, Field, Source};
use crate::located;
use crate::marks::Marks;
use crate::names::Names;
use crate::outer::{Reads, outer};
use crate::references;
use crate::repeats;

/// How one record reads its fields: the reads, and the bounds they need.
#[derive(Default)]
struct FieldReads {
    reads: Vec<Tokens>,
    predicates: Vec<WherePredicate>,
}

pub fn expand(item: ItemStruct, marks: Marks) -> Result<Tokens> {
    let Marks {
        scalar,
        referable,
        root,
        joined,
    } = marks;
    let names = Names::new(
        &item.vis,
        &item.ident,
        &item.generics,
        item.attrs,
        referable,
    )?;
    if names.options.tag.is_some() {
        return Err(Error::new_spanned(&item.ident, "`tag` is for an enum"));
    }
    if referable && names.options.shorthand {
        return Err(Error::new_spanned(
            &item.ident,
            "a shorthand reads a `!ref` as its value, so it takes no reference to itself",
        ));
    }
    let fields = field::fields(item.fields, scalar)?;
    let Names {
        literal,
        addition,
        generics,
        ..
    } = &names;
    let (_, ty_generics, _) = generics.split_for_impl();
    let parameters = Parameters::new(&names, &fields);
    let body = body(&names, &fields, &parameters, !root);
    let parameters_value = &parameters.value;
    if scalar {
        return Ok(scalar_impls(&names, &body));
    }

    let (literal_reads, addition_reads, shorthand_predicates) = field_reads(&names, &fields)?;
    let required = required(&fields);
    let field_names: Vec<&Ident> = fields.iter().map(|field| &field.name).collect();
    let outer = outer(
        &names,
        &Reads {
            names: true,
            fields: true,
        },
        Some(quote!(#addition #ty_generics)),
    );
    let shorthand = names.options.shorthand.then_some(shorthand_predicates);
    let literal_impls = if root {
        root_impl(&names, &fields, parameters_value)?
    } else {
        record_impls(
            &names,
            literal,
            &field_names,
            parameters_value,
            literal_reads,
            shorthand,
            Some(required),
        )
    };
    let addition_impls = record_impls(
        &names,
        addition,
        &field_names,
        parameters_value,
        addition_reads,
        None,
        None,
    );
    let literal_located = (!root).then(|| located::record(&names, literal));
    let addition_definition = addition_definition(&names, &fields, &parameters);
    let literal_walk = walk(&names, literal, &fields, children::field_step, joined);
    let addition_walk = walk(&names, addition, &fields, children::addition_step, joined);
    let (literal_body, literal_predicates) = references::fields(&fields);
    let literal_references =
        references::implement(&names, literal, literal_predicates, &literal_body);
    let (addition_body, addition_predicates) = references::additions(&fields);
    let addition_references =
        references::implement(&names, addition, addition_predicates, &addition_body);
    // A layout joins bit by bit, and a root has no other module's at its path (0092).
    let (repeats_body, repeats_predicates) = if joined || root {
        (quote!(), Vec::new())
    } else {
        repeats::fields(&fields)
    };
    let literal_repeats = repeats::implement(&names, literal, repeats_predicates, &repeats_body);
    Ok(quote! {
        #outer
        #body
        #literal_impls
        #literal_walk
        #addition_walk
        #literal_references
        #addition_references
        #literal_located
        #literal_repeats
        #addition_definition
        #addition_impls
    })
}

/// A scalar record: read from one scalar, with nothing to walk, and compared as one value (0092).
fn scalar_impls(names: &Names, body: &Tokens) -> Tokens {
    let literal = &names.literal;
    let reads = Reads {
        names: false,
        fields: false,
    };
    let outer = outer(names, &reads, None);
    let walk = children::implement(names, literal, Vec::new(), &quote!());
    let references = references::implement(names, literal, Vec::new(), &quote!());
    let located = located::record(names, literal);
    let repeats = repeats::implement(names, literal, Vec::new(), &repeats::find_value());
    quote!(#outer #body #walk #references #located #repeats)
}

/// The walk of the record type `ty`, the literal or the addition: each field takes the `step`
/// it has, or, for a type marked `joined`, the value is handed to the builder (0048).
fn walk(
    names: &Names,
    ty: &Ident,
    fields: &[Field],
    step: fn(&Field) -> Option<children::Step>,
    joined: bool,
) -> Tokens {
    let (_, ty_generics, _) = names.generics.split_for_impl();
    let (body, predicates) = if joined {
        children::handed(&parse_quote!(#ty #ty_generics))
    } else {
        children::steps(fields.iter().filter_map(step))
    };
    children::implement(names, ty, predicates, &body)
}

/// The addition of a record (0071): what each field adds, and the place it was read at, which
/// it keeps like any record read from YAML (0091).
fn addition_definition(names: &Names, fields: &[Field], parameters: &Parameters) -> Tokens {
    let Names {
        visibility,
        addition,
        generics,
        ..
    } = names;
    let (impl_generics, ty_generics, _) = generics.split_for_impl();
    let definition_where = &generics.where_clause;
    let addition_fields = fields.iter().map(|Field { name, ty, .. }| {
        let addition = children::optional_addition(ty);
        quote!(#name: #addition)
    });
    let parameters_field = &parameters.field;
    let parameters_getter = &parameters.getter;
    let place = located::place_type();
    let located = located::record(names, addition);
    let keyed = addition_keyed(names, fields);
    quote! {
        #[derive(Debug, ::derive_getters::Getters)]
        #[allow(clippy::struct_field_names, reason = "a record's fields are named by its YAML keys")]
        #visibility struct #addition #generics #definition_where {
            #(#addition_fields,)*
            place: #place,
            #parameters_getter
            #parameters_field
        }

        #located

        impl #impl_generics ::bedrock_declaration::augment::augmentable::Augmentable for #addition #ty_generics #definition_where {
            type Addition = ::bedrock_declaration::augment::nothing::Nothing;
            type AdditionField = ::core::option::Option<::bedrock_declaration::augment::nothing::Nothing>;
        }

        #keyed
    }
}

/// `Keyed` for a record's addition: the name the field that keeps one holds (0071).
fn addition_keyed(names: &Names, fields: &[Field]) -> Tokens {
    let addition = &names.addition;
    let mut predicates: Vec<WherePredicate> = Vec::new();
    let mut keys = Vec::new();
    for Field { name, ty, .. } in fields {
        let field = children::optional_addition(ty);
        predicates.push(parse_quote!(#field: ::bedrock_declaration::augment::keyed::Keyed));
        keys.push(quote! {
            .or_else(|| ::bedrock_declaration::augment::keyed::Keyed::key(&self.#name))
        });
    }
    let (impl_generics, ty_generics, _) = names.generics.split_for_impl();
    let (where_clause, check) = names.where_with(predicates);
    quote! {
        #check

        impl #impl_generics ::bedrock_declaration::augment::keyed::Keyed for #addition #ty_generics #where_clause {
            fn key(&self) -> ::core::option::Option<&::bedrock_declaration::value::name::Name> {
                ::core::option::Option::None #(#keys)*
            }
        }
    }
}

/// The literal form: the record's fields, the place it was read at unless it has no file of its own
/// (`keeps_place`), and a field keeping the type parameters no field names.
fn body(names: &Names, fields: &[Field], parameters: &Parameters, keeps_place: bool) -> Tokens {
    let Names {
        visibility,
        literal,
        generics,
        ..
    } = names;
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
    let Parameters { field, getter, .. } = parameters;
    let literal_attributes = names.literal_attributes();
    let place = keeps_place.then(|| {
        let place = located::place_type();
        quote! {
            /// The YAML node it was read from (0091).
            place: #place,
        }
    });
    quote! {
        #(#literal_attributes)*
        #[derive(Debug, ::derive_getters::Getters)]
        #[allow(clippy::struct_field_names, reason = "a record's fields are named by its YAML keys")]
        #visibility struct #literal #generics #definition_where {
            #(#body_fields,)*
            #place
            #getter
            #field
        }
    }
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
        let addition_ty = children::optional_addition(ty);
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

/// Whether the fields write each key the record requires, one expression a field that is a key
/// (0092). A child in files of its own is no key.
fn required(fields: &[Field]) -> Vec<Tokens> {
    fields
        .iter()
        .filter_map(|Field { ty, source, .. }| match source.as_ref()? {
            Source::Key { key, .. } => Some(quote! {
                (!<#ty as ::bedrock_declaration::reading::from_key::FromKey>::REQUIRED || __fields.has(#key))
            }),
            Source::KeyNames { key, .. } => Some(quote! {
                (!<#ty as ::bedrock_declaration::reading::file::from_names::FromNames>::REQUIRED || __fields.has(#key))
            }),
            Source::Flatten => Some(quote! {
                <#ty as ::bedrock_declaration::reading::from_fields::FromFields>::writes_required(__fields, __context)
            }),
            Source::Part { .. } | Source::KeyOrPart { .. } | Source::List { .. } => None,
        })
        .collect()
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

/// What a source reads, and the bound the field type needs for it.
fn source_read(source: &Source, ty: &Type, place: &Tokens) -> (Tokens, Tokens) {
    match source {
        Source::Key { key, .. } => (
            quote!(__fields.read::<#ty>(#key, __context)),
            quote!(::bedrock_declaration::reading::from_key::FromKey),
        ),
        Source::KeyNames { key, item } => (
            quote!(__fields.read_names::<#ty>(#key, #item, __context)),
            quote!(::bedrock_declaration::reading::file::from_names::FromNames),
        ),
        Source::Flatten => (
            quote!(<#ty as ::bedrock_declaration::reading::from_fields::FromFields>::read_required(__fields, __context)),
            quote!(::bedrock_declaration::reading::from_fields::FromFields),
        ),
        Source::Part { .. } | Source::List { .. } => {
            child_read(source, ty, &quote!(__context.directory()), place)
                .expect("a part or a list is a child")
        }
        Source::KeyOrPart {
            key,
            directory,
            file,
            ..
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
    }
}

/// What a child in files of its own reads, under the directory `directory` and asked at `place`
/// (an `Option<&Place>`), and the bound the field type needs for it. Nothing when the source is
/// not a child.
fn child_read(
    source: &Source,
    ty: &Type,
    directory: &Tokens,
    place: &Tokens,
) -> Option<(Tokens, Tokens)> {
    match source {
        Source::Part {
            directory: child,
            file,
            ..
        } => Some((
            quote! {
                <#ty as ::bedrock_declaration::reading::file::from_file::FromFile>::read_file(
                    &#directory.join(#child).join(#file),
                    #place,
                )
            },
            quote!(::bedrock_declaration::reading::file::from_file::FromFile),
        )),
        Source::List {
            directory: child,
            list,
            item,
        } => Some((
            quote! {
                <#ty as ::bedrock_declaration::reading::file::from_directory::FromDirectory>::read_directory(
                    &#directory.join(#child),
                    #list,
                    #item,
                    #place,
                )
            },
            quote!(::bedrock_declaration::reading::file::from_directory::FromDirectory),
        )),
        Source::Key { .. }
        | Source::KeyNames { .. }
        | Source::Flatten
        | Source::KeyOrPart { .. } => None,
    }
}

/// `FromRoot` for a record with no file of its own (0042): each child is read from its files
/// under the directory, asked at no place, since the root read no YAML (0091).
fn root_impl(names: &Names, fields: &[Field], parameters: &Tokens) -> Result<Tokens> {
    let Names {
        literal, generics, ..
    } = names;
    let (impl_generics, ty_generics, _) = generics.split_for_impl();
    let mut reads = Vec::new();
    let mut predicates: Vec<WherePredicate> = Vec::new();
    for Field {
        name, ty, source, ..
    } in fields
    {
        let (read, bound) = source
            .as_ref()
            .and_then(|source| {
                child_read(
                    source,
                    ty,
                    &quote!(__directory),
                    &quote!(::core::option::Option::None),
                )
            })
            .ok_or_else(|| {
                Error::new_spanned(
                    name,
                    "a root reads no YAML; each field is `#[child(file = ...)]` or `#[child(list = ..., item = ...)]`",
                )
            })?;
        reads.push(quote!(let #name = __failures.keep(#read);));
        predicates.push(parse_quote!(#ty: #bound));
    }
    let field_names: Vec<&Ident> = fields.iter().map(|field| &field.name).collect();
    let (where_clause, check) = names.where_with(predicates);
    Ok(quote! {
        #check

        impl #impl_generics ::bedrock_declaration::reading::file::from_root::FromRoot for #literal #ty_generics #where_clause {
            fn read_root(
                __directory: &::std::path::Path,
            ) -> ::core::result::Result<Self, ::bedrock_declaration::Failures> {
                let mut __failures = ::bedrock_declaration::Failures::default();
                #(#reads)*
                let (#(::core::option::Option::Some(#field_names),)*) = (#(#field_names,)*) else {
                    return ::core::result::Result::Err(__failures);
                };
                ::core::result::Result::Ok(Self { #(#field_names,)* #parameters })
            }
        }
    })
}

impl FieldReads {
    fn push(&mut self, name: &Ident, ty: &Type, source: &Source, base: Option<Lookup<'_>>) {
        let place = quote!(::core::option::Option::Some(
            &__context.place(__fields.record())
        ));
        let (read, bound) = source_read(source, ty, &place);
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
            Some(Lookup::Path(path)) => Some(
                quote!(::bedrock_declaration::reference::path::Path::parse(#path)
                    .and_then(::bedrock_declaration::reference::path::parsed::Parsed::absolute)),
            ),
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

/// `FromFields` and `FromYaml` for the record `ty` of the names, from its field reads. The record
/// keeps the node it was read from.
fn record_impls(
    names: &Names,
    ty: &Ident,
    field_names: &[&Ident],
    parameters: &Tokens,
    field_reads: FieldReads,
    shorthand: Option<Vec<WherePredicate>>,
    required: Option<Vec<Tokens>>,
) -> Tokens {
    let (impl_generics, ty_generics, _) = names.generics.split_for_impl();
    let fields_place = quote!(place: __context.place(__fields.record()),);
    let yaml_place = quote!(place: context.place(yaml),);
    let FieldReads { reads, predicates } = field_reads;
    let (fields_where, fields_check) = names.where_with(predicates);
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
            ::core::result::Result::Ok(Self { #(#field_names,)* #yaml_place #parameters })
        }
    } else {
        quote!(::bedrock_declaration::reading::fields::Fields::read_record(
            yaml, context
        ))
    };
    let (record_where, record_check) = names.where_with(record_predicates);
    let (fields_required, yaml_required) = required.map_or_else(
        || (quote!(), quote!()),
        |required| {
            (
                quote! {
                    fn writes_required(
                        __fields: &::bedrock_declaration::reading::fields::Fields<'_>,
                        __context: &::bedrock_declaration::Context,
                    ) -> bool {
                        true #(&& #required)*
                    }
                },
                quote! {
                    fn writes_required(
                        yaml: &::bedrock_declaration::saphyr::MarkedYamlOwned,
                        context: &::bedrock_declaration::Context,
                    ) -> bool {
                        // What is no mapping of keys is left to reading.
                        ::bedrock_declaration::reading::fields::Fields::new(yaml, context).map_or(true, |__fields| {
                            <Self as ::bedrock_declaration::reading::from_fields::FromFields>::writes_required(&__fields, context)
                        })
                    }
                },
            )
        },
    );
    quote! {
        #fields_check
        #record_check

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
                ::core::result::Result::Ok(::core::option::Option::Some(Self { #(#field_names,)* #fields_place #parameters }))
            }

            #fields_required
        }

        impl #impl_generics ::bedrock_declaration::reading::from_yaml::FromYaml for #ty #ty_generics #record_where {
            fn read_yaml(
                yaml: &::bedrock_declaration::saphyr::MarkedYamlOwned,
                context: &mut ::bedrock_declaration::Context,
            ) -> ::core::result::Result<Self, ::bedrock_declaration::Failures> {
                #read_yaml
            }

            #yaml_required
        }
    }
}
