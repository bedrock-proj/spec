use syn::{Attribute, Error, Fields, Ident, LitStr, Result, Type, Visibility};

/// Where a record field comes from.
pub enum Source {
    /// A key; names under it are looked up in what `base` points at (0061).
    Key {
        key: LitStr,
        base: Option<Base>,
    },
    /// A key with names under it, and the file of each name's item (0086).
    KeyNames {
        key: LitStr,
        item: LitStr,
    },
    Flatten,
    /// A child in a file of its own. `part` is its path part; a child that is not in paths has
    /// none (0086). With `node`, the child is the node at its directory, with no part of its own
    /// (0043).
    Part {
        directory: LitStr,
        file: LitStr,
        part: Option<LitStr>,
        node: bool,
    },
    /// A key, or else a child file; not both.
    KeyOrPart {
        key: LitStr,
        directory: LitStr,
        file: LitStr,
        part: Option<LitStr>,
        node: bool,
    },
    /// A list file, and the file of each item it names.
    List {
        directory: LitStr,
        list: LitStr,
        item: LitStr,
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
    /// `#[members]`: the field is a collection whose items are members of the node it is in
    /// (0043, 0048).
    pub members: bool,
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
            let (members, attributes) = members(field.attrs)?;
            let (source, attributes) = source(attributes)?;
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
                members,
            })
        })
        .collect()
}

/// Whether a field is marked `#[members]`, and its other attributes.
fn members(attributes: Vec<Attribute>) -> Result<(bool, Vec<Attribute>)> {
    let mut members = false;
    let mut kept = Vec::new();
    for attribute in attributes {
        if attribute.path().is_ident("members") {
            attribute.meta.require_path_only()?;
            if members {
                return Err(Error::new_spanned(attribute, "`members` is written twice"));
            }
            members = true;
        } else {
            kept.push(attribute);
        }
    }
    Ok((members, kept))
}

fn source(attributes: Vec<Attribute>) -> Result<(Option<Source>, Vec<Attribute>)> {
    let mut source = None;
    let mut kept = Vec::new();
    for attribute in attributes {
        if attribute.path().is_ident("yaml") {
            let mut key = None;
            let mut base = None;
            let mut item = None;
            attribute.parse_nested_meta(|meta| {
                if meta.path.is_ident("key") {
                    key = Some(meta.value()?.parse()?);
                } else if meta.path.is_ident("item") {
                    item = Some(meta.value()?.parse()?);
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
                        "a field takes `#[yaml(key = ..., base = ..., item = ...)]` or `#[yaml(flatten)]`",
                    ));
                }
                Ok(())
            })?;
            match (key, base, item) {
                (Some(key), base, None) => source = Some(Source::Key { key, base }),
                (Some(key), None, Some(item)) => source = Some(Source::KeyNames { key, item }),
                (Some(_), Some(_), Some(_)) => {
                    return Err(Error::new_spanned(
                        attribute,
                        "`base` and `item` are for different fields",
                    ));
                }
                (None, Some(_), _) => {
                    return Err(Error::new_spanned(attribute, "`base` goes with `key`"));
                }
                (None, None, Some(_)) => {
                    return Err(Error::new_spanned(attribute, "`item` goes with `key`"));
                }
                (None, None, None) => {}
            }
        } else if attribute.path().is_ident("child") {
            source = Some(match (source.take(), child(&attribute)?) {
                (None, child) => child,
                (
                    Some(Source::Key { key, base: None }),
                    Source::Part {
                        directory,
                        file,
                        part,
                        node,
                    },
                ) => Source::KeyOrPart {
                    key,
                    directory,
                    file,
                    part,
                    node,
                },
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
    let mut file = None;
    let mut list = None;
    let mut item = None;
    let mut part = None;
    let mut node = false;
    attribute.parse_nested_meta(|meta| {
        if meta.path.is_ident("node") {
            if node {
                return Err(meta.error("`node` is written twice"));
            }
            node = true;
            return Ok(());
        }
        let value: LitStr = meta.value()?.parse()?;
        if meta.path.is_ident("directory") {
            directory = Some(value);
        } else if meta.path.is_ident("file") {
            file = Some(value);
        } else if meta.path.is_ident("list") {
            list = Some(value);
        } else if meta.path.is_ident("item") {
            item = Some(value);
        } else if meta.path.is_ident("part") {
            part = Some(value);
        } else {
            return Err(
                meta.error("a child takes `directory`, `file`, `part`, `node`, `list` or `item`")
            );
        }
        Ok(())
    })?;
    if node && directory.is_none() {
        return Err(Error::new_spanned(
            attribute,
            "a `node` child is the node at its directory; it takes `directory`",
        ));
    }
    let directory = directory.unwrap_or_else(|| LitStr::new(".", attribute.pound_token.span));
    match (file, list, item, part, node) {
        (Some(file), None, None, part, node) if !(part.is_some() && node) => Ok(Source::Part {
            directory,
            file,
            part,
            node,
        }),
        (None, Some(list), Some(item), None, false) => Ok(Source::List {
            directory,
            list,
            item,
        }),
        _ => Err(Error::new_spanned(
            attribute,
            "a child takes `file` and maybe one of `part` and `node`, or `list` and `item`",
        )),
    }
}

#[cfg(test)]
mod tests {
    use syn::{Attribute, parse_quote};

    use super::child;

    #[test]
    fn a_node_child_with_its_directory_is_read() {
        let attribute: Attribute =
            parse_quote!(#[child(directory = "inner", file = "inner.yaml", node)]);
        assert!(child(&attribute).is_ok());
    }

    #[test]
    fn a_node_child_without_a_directory_is_refused() {
        let attribute: Attribute = parse_quote!(#[child(file = "inner.yaml", node)]);
        assert!(child(&attribute).is_err());
    }

    #[test]
    fn node_written_twice_is_refused() {
        let attribute: Attribute =
            parse_quote!(#[child(directory = "inner", file = "inner.yaml", node, node)]);
        assert!(child(&attribute).is_err());
    }
}
