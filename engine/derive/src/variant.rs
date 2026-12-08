use syn::{Attribute, Error, Fields, Ident, ItemEnum, LitStr, Result, Type};

/// What chooses a variant.
pub enum Choice {
    /// A word: the scalar, or the word of the type's tag key.
    Word(LitStr),
    /// A key the mapping writes (0038).
    Key(LitStr),
    /// A `!ref`: the variant holds a reference to a declaration of another type.
    Reference,
    /// Nothing: the variant takes what no other one takes.
    Other,
}

/// A variant: what chooses it, and the record it holds when it holds one.
pub struct Variant {
    pub attributes: Vec<Attribute>,
    pub name: Ident,
    pub choice: Choice,
    pub record: Option<Type>,
}

pub fn variants(item: &ItemEnum) -> Result<Vec<Variant>> {
    item.variants
        .iter()
        .map(|variant| {
            let mut choice = Choice::Other;
            let mut attributes = Vec::new();
            for attribute in &variant.attrs {
                if attribute.path().is_ident("yaml") {
                    attribute.parse_nested_meta(|meta| {
                        if meta.path.is_ident("word") {
                            choice = Choice::Word(meta.value()?.parse()?);
                            Ok(())
                        } else if meta.path.is_ident("key") {
                            choice = Choice::Key(meta.value()?.parse()?);
                            Ok(())
                        } else if meta.path.is_ident("reference") {
                            choice = Choice::Reference;
                            Ok(())
                        } else {
                            Err(meta.error(
                                "a variant takes `#[yaml(word = ...)]`, `#[yaml(key = ...)]` or `#[yaml(reference)]`",
                            ))
                        }
                    })?;
                } else {
                    attributes.push(attribute.clone());
                }
            }
            let record = match &variant.fields {
                Fields::Unit => None,
                Fields::Unnamed(fields) if fields.unnamed.len() == 1 => {
                    Some(fields.unnamed[0].ty.clone())
                }
                other => {
                    return Err(Error::new_spanned(
                        other,
                        "a variant holds nothing or one record",
                    ));
                }
            };
            if record.is_none() && !matches!(choice, Choice::Word(_)) {
                return Err(Error::new_spanned(
                    &variant.ident,
                    "a variant that holds nothing takes `#[yaml(word = ...)]`",
                ));
            }
            Ok(Variant {
                attributes,
                name: variant.ident.clone(),
                choice,
                record,
            })
        })
        .collect()
}
