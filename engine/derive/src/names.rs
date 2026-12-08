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
    pub tag: Option<LitStr>,
    pub shorthand: bool,
}

/// The names and generics shared by every item the macro gives out.
pub struct Names {
    pub visibility: Visibility,
    pub name: Ident,
    /// Whether the type has a `Reference` branch; without one, its literal form is the type.
    pub referable: bool,
    /// The literal form: the name with `Literal` after it, or the name itself.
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
        referable: bool,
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
            referable,
            literal: if referable {
                format_ident!("{}Literal", name)
            } else {
                name.clone()
            },
            addition: format_ident!("{}Addition", name),
            generics,
            attributes,
            options,
        })
    }

    /// The type's own attributes, such as its documentation, on the literal form when it is
    /// the type.
    pub fn literal_attributes(&self) -> &[Attribute] {
        if self.referable {
            &[]
        } else {
            &self.attributes
        }
    }

    /// Whether `predicate` names a type, lifetime or const parameter. One that names none is not
    /// a bound: it would make a type that holds itself ask for itself. `where_with` has it checked
    /// on its own.
    fn mentions_parameter(&self, predicate: &WherePredicate) -> bool {
        let parameters: Vec<&Ident> = self
            .generics
            .type_params()
            .map(|parameter| &parameter.ident)
            .chain(
                self.generics
                    .const_params()
                    .map(|parameter| &parameter.ident),
            )
            .collect();
        let lifetimes: Vec<&Ident> = self
            .generics
            .lifetimes()
            .map(|parameter| &parameter.lifetime.ident)
            .collect();
        mentions(quote!(#predicate), &parameters, &lifetimes)
    }

    /// The type parameters no field type names.
    pub fn unused_parameters<'t>(&self, types: impl IntoIterator<Item = &'t Type>) -> Vec<Ident> {
        let types: Vec<&Type> = types.into_iter().collect();
        self.generics
            .type_params()
            .map(|parameter| &parameter.ident)
            .filter(|parameter| {
                !types
                    .iter()
                    .any(|ty| mentions(quote!(#ty), &[parameter], &[]))
            })
            .cloned()
            .collect()
    }

    /// The generics' own predicates and `predicates`, each once.
    pub fn predicates_with(
        &self,
        predicates: impl IntoIterator<Item = WherePredicate>,
    ) -> Punctuated<WherePredicate, Token![,]> {
        let mut all: Punctuated<WherePredicate, Token![,]> = self
            .generics
            .where_clause
            .as_ref()
            .map_or_else(Punctuated::new, |clause| clause.predicates.clone());
        for predicate in predicates {
            if !all.iter().any(|written| *written == predicate) {
                all.push(predicate);
            }
        }
        all
    }

    /// A `where` clause of `predicates`, or nothing when there are none.
    pub fn where_clause(&self, predicates: impl IntoIterator<Item = WherePredicate>) -> Tokens {
        let all = self.predicates_with(predicates);
        if all.is_empty() {
            quote!()
        } else {
            quote!(where #all)
        }
    }

    /// A where clause of the generics' own predicates and those of `predicates` that name a
    /// parameter, each once; and an item that has the compiler check the others.
    ///
    /// A predicate that names no parameter is not a bound: on a type that holds itself it
    /// would ask for the impl it bounds. Left out, a wrong path in it would never be compiled, so
    /// it goes in the `where` clause of a function of its own, which the compiler checks where it
    /// is written: a path that names nothing fails to resolve, and a bound that does not hold fails
    /// as a bound with no parameter.
    pub fn where_with(&self, predicates: Vec<WherePredicate>) -> (Tokens, Tokens) {
        let (bounds, checked): (Vec<WherePredicate>, Vec<WherePredicate>) = predicates
            .into_iter()
            .partition(|predicate| self.mentions_parameter(predicate));
        let check = if checked.is_empty() {
            quote!()
        } else {
            quote! {
                const _: fn() = {
                    fn __holds() where #(#checked,)* {}
                    __holds
                };
            }
        };
        (self.where_clause(bounds), check)
    }
}

fn type_options(attributes: Vec<Attribute>) -> Result<(TypeOptions, Vec<Attribute>)> {
    let mut options = TypeOptions::default();
    let mut kept = Vec::new();
    for attribute in attributes {
        if attribute.path().is_ident("yaml") {
            attribute.parse_nested_meta(|meta| {
                if meta.path.is_ident("tag") {
                    options.tag = Some(meta.value()?.parse()?);
                } else if meta.path.is_ident("shorthand") {
                    options.shorthand = true;
                } else {
                    return Err(
                        meta.error("a type takes `#[yaml(tag = ...)]` or `#[yaml(shorthand)]`")
                    );
                }
                Ok(())
            })?;
        } else {
            kept.push(attribute);
        }
    }
    Ok((options, kept))
}

/// Whether `tokens` name one of `parameters` (types and consts) or of `lifetimes`, each written
/// as a quote and its name.
fn mentions(tokens: Tokens, parameters: &[&Ident], lifetimes: &[&Ident]) -> bool {
    let mut quoted = false;
    tokens.into_iter().any(|token| {
        let lifetime = std::mem::replace(&mut quoted, false);
        match token {
            TokenTree::Ident(ident) if lifetime => lifetimes.contains(&&ident),
            TokenTree::Ident(ident) => parameters.contains(&&ident),
            TokenTree::Group(group) => mentions(group.stream(), parameters, lifetimes),
            TokenTree::Punct(punct) => {
                quoted = punct.as_char() == '\'';
                false
            }
            TokenTree::Literal(_) => false,
        }
    })
}

#[cfg(test)]
mod tests {
    use syn::{Generics, WherePredicate, parse_quote};

    use super::Names;

    fn names(generics: &Generics) -> Names {
        Names::new(
            &parse_quote!(pub),
            &parse_quote!(Sample),
            generics,
            Vec::new(),
            false,
        )
        .expect("the names")
    }

    #[test]
    fn a_predicate_that_names_no_parameter_is_still_checked() {
        let predicate: WherePredicate = parse_quote!(Latex: ::bedrock_declaration::wrong::FromKey);
        let written = quote::quote!(#predicate).to_string();
        let (where_clause, check) = names(&Generics::default()).where_with(vec![predicate]);
        assert!(where_clause.is_empty(), "{where_clause}");
        assert!(check.to_string().contains(&written), "{check}");
    }

    #[test]
    fn a_predicate_that_names_a_parameter_bounds_the_impl() {
        let predicate: WherePredicate =
            parse_quote!(T: ::bedrock_declaration::reading::from_key::FromKey);
        let written = quote::quote!(#predicate).to_string();
        let (where_clause, check) = names(&parse_quote!(<T>)).where_with(vec![predicate]);
        assert!(
            where_clause.to_string().contains(&written),
            "{where_clause}"
        );
        assert!(check.is_empty(), "{check}");
    }

    #[test]
    fn a_predicate_that_names_a_lifetime_parameter_bounds_the_impl() {
        let predicate: WherePredicate = parse_quote!(&'a str: ::core::marker::Copy);
        let (where_clause, check) = names(&parse_quote!(<'a>)).where_with(vec![predicate]);
        assert!(!where_clause.is_empty(), "{where_clause}");
        assert!(check.is_empty(), "{check}");
    }

    #[test]
    fn a_lifetime_named_like_a_type_is_not_the_type() {
        let predicate: WherePredicate = parse_quote!(a: ::core::marker::Copy);
        let (where_clause, check) = names(&parse_quote!(<'a>)).where_with(vec![predicate]);
        assert!(where_clause.is_empty(), "{where_clause}");
        assert!(!check.is_empty(), "{check}");
    }

    #[test]
    fn a_predicate_that_names_a_const_parameter_bounds_the_impl() {
        let predicate: WherePredicate = parse_quote!([u8; N]: ::core::marker::Copy);
        let (where_clause, check) =
            names(&parse_quote!(<const N: usize>)).where_with(vec![predicate]);
        assert!(!where_clause.is_empty(), "{where_clause}");
        assert!(check.is_empty(), "{check}");
    }
}
