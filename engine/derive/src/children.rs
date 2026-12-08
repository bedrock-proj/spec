use proc_macro2::TokenStream as Tokens;
use quote::quote;
use syn::{Ident, LitStr, Type, WherePredicate, parse_quote};

use crate::field::{Field, Source};
use crate::names::Names;

/// `Children` for the type `ty` of the names: its generics, `where` clause and the predicates the
/// walk needs, whether or not they name a parameter, and the `body` of `build_children`, which
/// has the builder as `__builder` and the path as `__at`.
pub fn implement(
    names: &Names,
    ty: &Ident,
    predicates: Vec<WherePredicate>,
    body: &Tokens,
) -> Tokens {
    let mut generics = names.generics.clone();
    generics.params.insert(0, parse_quote!('d));
    generics.params.push(parse_quote!(__B));
    let (impl_generics, _, _) = generics.split_for_impl();
    let (_, ty_generics, _) = names.generics.split_for_impl();
    let where_clause = names.where_clause(predicates);
    quote! {
        impl #impl_generics ::bedrock_declaration::building::children::Children<'d, __B> for #ty #ty_generics #where_clause {
            fn build_children(
                &'d self,
                __builder: &mut __B,
                __at: &::bedrock_declaration::building::segments::Segments<'d>,
            ) {
                #body
            }
        }
    }
}

/// The addition of the declaration type `ty`.
pub fn addition_type(ty: &Type) -> Type {
    parse_quote!(<#ty as ::bedrock_declaration::augment::augmentable::Augmentable>::Addition)
}

/// What a record's addition holds for a field of type `ty`: its addition, optional, or the name
/// it joins by (0071).
pub fn optional_addition(ty: &Type) -> Type {
    parse_quote!(<#ty as ::bedrock_declaration::augment::augmentable::Augmentable>::AdditionField)
}

/// The predicate that `ty` is walked.
pub fn walks(ty: &Type) -> WherePredicate {
    parse_quote!(#ty: ::bedrock_declaration::building::children::Children<'d, __B>)
}

/// The statement that walks the value `place` of type `ty` into its children, at `at`.
pub fn walk(place: &Tokens, at: &Tokens) -> Tokens {
    quote! {
        ::bedrock_declaration::building::children::Children::<'d, __B>::build_children(#place, __builder, #at);
    }
}

/// The statement and predicate for the field of an enum variant or a record.
pub struct Step {
    pub statement: Tokens,
    pub predicate: WherePredicate,
}

/// The directory a source names, if it names one.
fn directory(source: &Source) -> Option<&LitStr> {
    match source {
        Source::Part { directory, .. }
        | Source::KeyOrPart { directory, .. }
        | Source::List { directory, .. } => Some(directory),
        Source::Key { .. } | Source::KeyNames { .. } | Source::Flatten => None,
    }
}

/// Where a child that is a node of its own is built: at its path part below its directory, or,
/// with `node`, at its directory (0043). Nothing for a child the walk goes into.
fn node_at(source: &Source, below: &Tokens) -> Option<Tokens> {
    match source {
        Source::Part {
            part: Some(part), ..
        }
        | Source::KeyOrPart {
            part: Some(part), ..
        } => Some(quote!(#below.joined(#part))),
        Source::Part { node: true, .. } | Source::KeyOrPart { node: true, .. } => {
            Some(below.clone())
        }
        Source::Part { .. }
        | Source::KeyOrPart { .. }
        | Source::Key { .. }
        | Source::KeyNames { .. }
        | Source::Flatten
        | Source::List { .. } => None,
    }
}

/// How the walk treats a record's field: a child that is a node of its own is handed to the
/// builder at its path; anything else is walked into, below the field's directory.
pub fn field_step(field: &Field) -> Option<Step> {
    let Field {
        name, ty, source, ..
    } = field;
    let source = source.as_ref()?;
    let directory = directory(source);
    let below = directory.map_or_else(
        || quote!(__at.clone()),
        |directory| quote!(__at.joined(#directory)),
    );
    let Some(at) = node_at(source, &below) else {
        let at = directory.map_or_else(|| quote!(__at), |_| quote!(&#below));
        if field.members {
            return Some(members_step(&quote!(&self.#name), ty, &at));
        }
        return Some(Step {
            statement: walk(&quote!(&self.#name), &at),
            predicate: walks(ty),
        });
    };
    Some(Step {
        statement: quote! {
            <__B as ::bedrock_declaration::building::build::Build<'d, #ty>>::build(
                __builder, &self.#name, #at
            );
        },
        predicate: parse_quote!(__B: ::bedrock_declaration::building::build::Build<'d, #ty>),
    })
}

/// How the walk treats a field of an addition: what it adds is walked below the path the item
/// it adds to is at.
pub fn addition_step(field: &Field) -> Option<Step> {
    let Field {
        name, ty, source, ..
    } = field;
    let source = source.as_ref()?;
    let directory = directory(source);
    let below = directory.map_or_else(
        || quote!(__at.clone()),
        |directory| quote!(__at.joined(#directory)),
    );
    let at = match (node_at(source, &below), directory) {
        (Some(at), _) => quote!(&#at),
        (None, Some(_)) => quote!(&#below),
        (None, None) => quote!(__at),
    };
    let addition = optional_addition(ty);
    if field.members {
        return Some(members_step(&quote!(&self.#name), &addition, &at));
    }
    Some(Step {
        statement: walk(&quote!(&self.#name), &at),
        predicate: walks(&addition),
    })
}

/// The step that hands the items of the collection `place`, of type `ty`, to the builder as
/// members, at `at` (0048).
fn members_step(place: &Tokens, ty: &Type, at: &Tokens) -> Step {
    Step {
        statement: quote! {
            ::bedrock_declaration::building::members::Members::<'d, __B>::build_members(#place, __builder, #at);
        },
        predicate: parse_quote!(#ty: ::bedrock_declaration::building::members::Members<'d, __B>),
    }
}

/// The body and predicate of a walk that hands the value itself, of type `ty`, to the builder at
/// the path it is walked at: an addition the builder joins (0048).
pub fn handed(ty: &Type) -> (Tokens, Vec<WherePredicate>) {
    (
        quote! {
            <__B as ::bedrock_declaration::building::build::Build<'d, #ty>>::build(
                __builder, self, __at.clone()
            );
        },
        vec![parse_quote!(__B: ::bedrock_declaration::building::build::Build<'d, #ty>)],
    )
}

/// The body that runs each step, and the predicates they need.
pub fn steps(steps: impl IntoIterator<Item = Step>) -> (Tokens, Vec<WherePredicate>) {
    let (statements, predicates): (Vec<Tokens>, Vec<WherePredicate>) = steps
        .into_iter()
        .map(|step| (step.statement, step.predicate))
        .unzip();
    (quote!(#(#statements)*), predicates)
}
