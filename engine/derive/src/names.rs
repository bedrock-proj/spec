use proc_macro2::{TokenStream as Tokens, TokenTree};
use quote::{format_ident, quote};
use syn::punctuated::Punctuated;
use syn::{
    Attribute, GenericParam, Generics, Ident, LitStr, Result, Token, Type, Visibility,
    WherePredicate, parse_quote,
};

/// What the type-level `#[yaml(...)]` says.
#[derive(Default)]
pub struct TypeOptions {
    pub file: Option<LitStr>,
    pub tag: Option<LitStr>,
    pub shorthand: bool,
}

/// The names and generics shared by every item the macro gives out.
pub struct Names {
    pub visibility: Visibility,
    pub name: Ident,
    pub literal: Ident,
    pub addition: Ident,
    pub generics: Generics,
    pub attributes: Vec<Attribute>,
    pub options: TypeOptions,
}

impl Names {
    pub fn new(
        visibility: &Visibility,
        name: &Ident,
        generics: &Generics,
        attributes: Vec<Attribute>,
    ) -> Result<Self> {
        let mut generics = generics.clone();
        for parameter in &mut generics.params {
            if let GenericParam::Type(parameter) = parameter {
                parameter.bounds.push(parse_quote!(
                    ::bedrock_declaration::augment::declared::Declared
                ));
            }
        }
        let (options, attributes) = type_options(attributes)?;
        Ok(Self {
            visibility: visibility.clone(),
            name: name.clone(),
            literal: format_ident!("{}Literal", name),
            addition: format_ident!("{}Addition", name),
            generics,
            attributes,
            options,
        })
    }

    /// Whether `predicate` names a type parameter. One that names none is checked where the
    /// code needs it; as a bound it would make a type that holds itself ask for itself.
    fn mentions_parameter(&self, predicate: &WherePredicate) -> bool {
        let parameters: Vec<&Ident> = self
            .generics
            .type_params()
            .map(|parameter| &parameter.ident)
            .collect();
        mentions(quote!(#predicate), &parameters)
    }

    /// The type parameters no field type names.
    pub fn unused_parameters<'t>(&self, types: impl IntoIterator<Item = &'t Type>) -> Vec<Ident> {
        let types: Vec<&Type> = types.into_iter().collect();
        self.generics
            .type_params()
            .map(|parameter| &parameter.ident)
            .filter(|parameter| !types.iter().any(|ty| mentions(quote!(#ty), &[parameter])))
            .cloned()
            .collect()
    }

    /// A where clause: the generics' own and those of `predicates` that name a type parameter,
    /// each once.
    pub fn where_with(&self, predicates: Vec<WherePredicate>) -> Tokens {
        let mut all: Punctuated<WherePredicate, Token![,]> = self
            .generics
            .where_clause
            .as_ref()
            .map_or_else(Punctuated::new, |clause| clause.predicates.clone());
        for predicate in predicates {
            if self.mentions_parameter(&predicate)
                && !all.iter().any(|written| *written == predicate)
            {
                all.push(predicate);
            }
        }
        if all.is_empty() {
            quote!()
        } else {
            quote!(where #all)
        }
    }
}

fn type_options(attributes: Vec<Attribute>) -> Result<(TypeOptions, Vec<Attribute>)> {
    let mut options = TypeOptions::default();
    let mut kept = Vec::new();
    for attribute in attributes {
        if attribute.path().is_ident("yaml") {
            attribute.parse_nested_meta(|meta| {
                if meta.path.is_ident("file") {
                    options.file = Some(meta.value()?.parse()?);
                } else if meta.path.is_ident("tag") {
                    options.tag = Some(meta.value()?.parse()?);
                } else if meta.path.is_ident("shorthand") {
                    options.shorthand = true;
                } else {
                    return Err(meta.error(
                        "a type takes `#[yaml(file = ...)]`, `#[yaml(tag = ...)]` or `#[yaml(shorthand)]`",
                    ));
                }
                Ok(())
            })?;
        } else {
            kept.push(attribute);
        }
    }
    Ok((options, kept))
}

fn mentions(tokens: Tokens, parameters: &[&Ident]) -> bool {
    tokens.into_iter().any(|token| match token {
        TokenTree::Ident(ident) => parameters.contains(&&ident),
        TokenTree::Group(group) => mentions(group.stream(), parameters),
        TokenTree::Punct(_) | TokenTree::Literal(_) => false,
    })
}
