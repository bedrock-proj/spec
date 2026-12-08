use std::collections::HashSet;
use std::path::Path;

use derive_getters::Getters;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::element::Element;
use crate::augment::repeats::Repeats;
use crate::building::adds::Adds;
use crate::building::build::Build;
use crate::building::children::Children;
use crate::building::segments::Segments;
use crate::collection::Collection;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::file::from_directory::FromDirectory;
use crate::reading::file::from_names::FromNames;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;
use crate::reading::located::Located;
use crate::reference::references::References;
use crate::value::name::Name;

/// Items named by a list, in a list file or under a key, each read from `<name>/<item>`, the
/// item file the place names (0086).
#[derive(Debug, Getters)]
pub struct Directory<Item: Declared, Key: Declared = Name> {
    /// Each name as written, the key it is read as, and the item of its file.
    items: Vec<(String, Key, Element<Item>)>,
    /// The sequence of names it was read from (0091).
    place: Place,
}

impl<Item: Declared, Key: Declared> Located for Directory<Item, Key> {
    fn place(&self) -> &Place {
        &self.place
    }
}

impl<Item: Declared, Key: Declared> Collection for Directory<Item, Key> {
    type Item = Item;
}

impl<Item: Declared, Key: Declared> Augmentable for Directory<Item, Key> {
    type Addition = Self;
    type AdditionField = Option<Self::Addition>;
}

/// Each item is built under its name; an addition is told to the builder under the name it was
/// read for, and what it adds is walked there (0092). The name keeps the place of its key (0091).
impl<'d, Builder, Item, Key> Children<'d, Builder> for Directory<Item, Key>
where
    Item: Declared,
    Item::Addition: Children<'d, Builder> + Located,
    Key: Declared + Located,
    Builder: Build<'d, Item> + Adds<'d>,
{
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        for (name, key, element) in &self.items {
            let at = at.named(name, key.place());
            match element {
                Element::Item(item) => builder.build(item, at),
                Element::Addition(addition) => builder.build_addition(addition, at),
            }
        }
    }
}

impl<Item, Key> FromDirectory for Directory<Item, Key>
where
    Item: Declared + FromYaml,
    Item::Addition: FromFields,
    Key: Declared + FromYaml,
{
    fn read_directory(
        directory: &Path,
        list: &str,
        item: &str,
        asked_at: Option<&Place>,
    ) -> Result<Self, Failures> {
        let names: Names<Key> = Context::read_file(&directory.join(list), asked_at)?;
        names.read_items(directory, item)
    }
}

/// Names under a key of a record, each read from `<name>/<item>` beside the record's file.
impl<Item, Key> FromNames for Directory<Item, Key>
where
    Item: Declared + FromYaml,
    Item::Addition: FromFields,
    Key: Declared + FromYaml,
{
    fn read_names(
        yaml: &MarkedYamlOwned,
        context: &mut Context,
        item: &str,
    ) -> Result<Self, Failures> {
        let names = Names::<Key>::read_yaml(yaml, context)?;
        names.read_items(context.directory(), item)
    }
}

/// The names of a list, each read as a key, and the sequence they were read from.
struct Names<Key> {
    names: Vec<(Key, String, Place)>,
    place: Place,
}

impl<Key> Names<Key> {
    /// Reads the item of each name from `<name>/<item>` under `directory`.
    fn read_items<Item>(
        self,
        directory: &Path,
        item: &str,
    ) -> Result<Directory<Item, Key>, Failures>
    where
        Item: Declared + FromYaml,
        Item::Addition: FromFields,
        Key: Declared,
    {
        let mut failures = Failures::default();
        let items = self
            .names
            .into_iter()
            .filter_map(|(key, text, place)| {
                let file = directory.join(&text).join(item);
                failures
                    .keep(Context::read_file::<Element<Item>>(&file, Some(&place)))
                    .map(|item| (text, key, item))
            })
            .collect();
        failures.into_result().map(|()| Directory {
            items,
            place: self.place,
        })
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
        failures.into_result().map(|()| Self {
            names,
            place: context.place(yaml),
        })
    }
}

impl<Resolver, Item, Key> References<Resolver> for Directory<Item, Key>
where
    Item: Declared,
    Key: Declared + References<Resolver>,
    Element<Item>: References<Resolver>,
{
    fn resolve_references(&self, resolver: &mut Resolver) {
        for (_, key, element) in &self.items {
            key.resolve_references(resolver);
            element.resolve_references(resolver);
        }
    }
}

/// A collection joins item by item, so it repeats nothing itself (0092).
impl<Item: Declared, Key: Declared> Repeats for Directory<Item, Key> {
    fn find_repeated<'a>(&'a self, _earlier: &Self, _found: &mut Vec<&'a Place>) {}
}
