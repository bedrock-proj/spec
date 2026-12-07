use syn::{Attribute, Error, Fields, Ident, LitStr, Result, Type, Visibility};

/// Where a record field comes from.
pub enum Source {
    /// A key; names under it are looked up in what `base` points at (0061).
    Key {
        key: LitStr,
        base: Option<Base>,
    },
    Flatten,
    Part {
        directory: LitStr,
        file: LitStr,
    },
    /// A key, or else a child file; not both.
    KeyOrPart {
        key: LitStr,
        directory: LitStr,
        file: LitStr,
    },
    List {
        directory: LitStr,
        list: LitStr,
    },
}

/// Where the names under a key are looked up.
pub enum Base {
    /// What an earlier field of the record points at (0061).
    Field(Ident),
    /// The declaration at a path (0016).
    Path(LitStr),
}

pub struct Field {
    pub attributes: Vec<Attribute>,
    pub visibility: Visibility,
    pub name: Ident,
    pub ty: Type,
    pub source: Option<Source>,
}

/// The fields of a struct. A record field needs a source; a scalar's fields have none.
pub fn fields(fields: Fields, scalar: bool) -> Result<Vec<Field>> {
    let Fields::Named(fields) = fields else {
        return Err(Error::new_spanned(
            fields,
            "a declaration struct has named fields",
        ));
    };
    fields
        .named
        .into_iter()
        .map(|field| {
            let name = field
                .ident
                .clone()
                .ok_or_else(|| Error::new_spanned(&field, "a named field"))?;
            let (source, attributes) = source(field.attrs)?;
            if source.is_none() && !scalar {
                return Err(Error::new_spanned(
                    &name,
                    "a record field takes `#[yaml(...)]` or `#[child(...)]`",
                ));
            }
            Ok(Field {
                attributes,
                visibility: field.vis,
                name,
                ty: field.ty,
                source,
            })
        })
        .collect()
}

fn source(attributes: Vec<Attribute>) -> Result<(Option<Source>, Vec<Attribute>)> {
    let mut source = None;
    let mut kept = Vec::new();
    for attribute in attributes {
        if attribute.path().is_ident("yaml") {
            let mut key = None;
            let mut base = None;
            attribute.parse_nested_meta(|meta| {
                if meta.path.is_ident("key") {
                    key = Some(meta.value()?.parse()?);
                } else if meta.path.is_ident("base") {
                    let value = meta.value()?;
                    base = Some(if value.peek(LitStr) {
                        Base::Path(value.parse()?)
                    } else {
                        Base::Field(value.parse()?)
                    });
                } else if meta.path.is_ident("flatten") {
                    source = Some(Source::Flatten);
                } else {
                    return Err(meta.error(
                        "a field takes `#[yaml(key = ..., base = ...)]` or `#[yaml(flatten)]`",
                    ));
                }
                Ok(())
            })?;
            match (key, base) {
                (Some(key), base) => source = Some(Source::Key { key, base }),
                (None, Some(_)) => {
                    return Err(Error::new_spanned(attribute, "`base` goes with `key`"));
                }
                (None, None) => {}
            }
        } else if attribute.path().is_ident("child") {
            source = Some(match (source.take(), child(&attribute)?) {
                (None, child) => child,
                (Some(Source::Key { key, base: None }), Source::Part { directory, file }) => {
                    Source::KeyOrPart {
                        key,
                        directory,
                        file,
                    }
                }
                _ => {
                    return Err(Error::new_spanned(
                        attribute,
                        "a field is a key, a child, or a key and a child part",
                    ));
                }
            });
        } else {
            kept.push(attribute);
        }
    }
    Ok((source, kept))
}

fn child(attribute: &Attribute) -> Result<Source> {
    let mut directory = None;
    let mut list = None;
    let mut part = None;
    attribute.parse_nested_meta(|meta| {
        let value: LitStr = meta.value()?.parse()?;
        if meta.path.is_ident("directory") {
            directory = Some(value);
        } else if meta.path.is_ident("list") {
            list = Some(value);
        } else if meta.path.is_ident("part") {
            part = Some(value);
        } else {
            return Err(meta.error("a child takes `directory`, `list` or `part`"));
        }
        Ok(())
    })?;
    let directory = directory.unwrap_or_else(|| LitStr::new(".", attribute.pound_token.span));
    match (list, part) {
        (Some(list), None) => Ok(Source::List { directory, list }),
        (None, Some(part)) => {
            let file = LitStr::new(&format!("{}.yaml", part.value()), part.span());
            Ok(Source::Part { directory, file })
        }
        _ => Err(Error::new_spanned(
            attribute,
            "a child takes one of `list` and `part`",
        )),
    }
}
