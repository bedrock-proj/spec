use std::collections::HashSet;
use std::path::Path;

use derive_visitor::Drive;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::element::Element;
use crate::collection::Collection;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::file::declaration::Declaration;
use crate::reading::file::from_directory::FromDirectory;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;
use crate::value::name::Name;

/// Items named by a list, in a list file or under a key, each read from `<name>/<its file>`.
#[derive(Debug, Drive)]
pub struct Directory<Item: Declared, Key: Declared = Name> {
    items: Vec<(Key, Element<Item>)>,
}

impl<Item: Declared, Key: Declared> Collection for Directory<Item, Key> {
    type Item = Item;
}

impl<Item: Declared, Key: Declared> Augmentable for Directory<Item, Key> {
    type Addition = Self;
}

impl<Item, Key> FromDirectory for Directory<Item, Key>
where
    Item: Declared + Declaration,
    Item::Addition: FromFields,
    Key: Declared + FromYaml,
{
    fn read_directory(directory: &Path, list: &str, asked_at: &Place) -> Result<Self, Failures> {
        let names: Names<Key> = Context::read_file(&directory.join(list), Some(asked_at))?;
        names.read_items(directory)
    }
}

/// Names under a key of a record, each read from `<name>/<its file>` beside the record's file.
impl<Item, Key> FromYaml for Directory<Item, Key>
where
    Item: Declared + Declaration,
    Item::Addition: FromFields,
    Key: Declared + FromYaml,
{
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let names = Names::<Key>::read_yaml(yaml, context)?;
        names.read_items(context.directory())
    }
}

/// The names of a list, each read as a key.
struct Names<Key> {
    names: Vec<(Key, String, Place)>,
}

impl<Key> Names<Key> {
    /// Reads the item of each name from `<name>/<its file>` under `directory`.
    fn read_items<Item>(self, directory: &Path) -> Result<Directory<Item, Key>, Failures>
    where
        Item: Declared + Declaration,
        Item::Addition: FromFields,
        Key: Declared,
    {
        let mut failures = Failures::default();
        let items = self
            .names
            .into_iter()
            .filter_map(|(key, text, place)| {
                let file = directory.join(&text).join(Item::FILE);
                failures
                    .keep(Context::read_file::<Element<Item>>(&file, Some(&place)))
                    .map(|item| (key, item))
            })
            .collect();
        failures.into_result().map(|()| Directory { items })
    }
}

impl<Key: FromYaml> FromYaml for Names<Key> {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let mut failures = Failures::default();
        let mut seen = HashSet::new();
        let mut names = Vec::new();
        for name in context.sequence(yaml)? {
            let Some((text, _)) = failures.keep(context.untagged_scalar(name)) else {
                continue;
            };
            if !seen.insert(text) {
                failures.push(Failure::at(name, context, Kind::Repeated(text.to_owned())));
                continue;
            }
            if let Some(key) = failures.keep(Key::read_yaml(name, context)) {
                names.push((key, text.to_owned(), context.place(name)));
            }
        }
        failures.into_result().map(|()| Self { names })
    }
}
