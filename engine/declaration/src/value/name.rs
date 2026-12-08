use std::borrow::Borrow;
use std::hash::{Hash, Hasher};

use derive_getters::Getters;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::keyed::Keyed;
use crate::augment::nothing::Nothing;
use crate::augment::repeats::Repeats;
use crate::building::children::Children;
use crate::building::segments::Segments;
use crate::failure::failures::Failures;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;
use crate::reading::located::Located;
use crate::reference::references::References;

/// The name of a collection item: a key of the collection, not a reference.
#[derive(Debug, Getters)]
pub struct Name {
    text: String,
    /// The scalar it was read from (0091).
    place: Place,
}

impl FromYaml for Name {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let (text, _) = context.untagged_scalar(yaml)?;
        Ok(Self {
            text: text.to_owned(),
            place: context.place(yaml),
        })
    }
}

/// A name is its text: its place is not part of its meaning (0091), so two names of one text are
/// equal wherever they were read.
impl PartialEq for Name {
    fn eq(&self, other: &Self) -> bool {
        self.text == other.text
    }
}

impl Eq for Name {}

impl Hash for Name {
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.text.hash(state);
    }
}

/// A name is looked up by its text.
impl Borrow<str> for Name {
    fn borrow(&self) -> &str {
        &self.text
    }
}

impl Located for Name {
    fn place(&self) -> &Place {
        &self.place
    }
}

/// A name adds nothing as an item; a record's addition keeps its name, required, as the key it
/// joins by (0071).
impl Augmentable for Name {
    type Addition = Nothing;
    type AdditionField = Name;
}

impl Keyed for Name {
    fn key(&self) -> Option<&Name> {
        Some(self)
    }
}

impl<'d, Builder> Children<'d, Builder> for Name {
    fn build_children(&'d self, _builder: &mut Builder, _at: &Segments<'d>) {}
}

impl<Resolver> References<Resolver> for Name {
    fn resolve_references(&self, _resolver: &mut Resolver) {}
}

/// A name both write is the key they join by, equal by construction, so it is not compared
/// (0092).
impl Repeats for Name {
    fn find_repeated<'a>(&'a self, _earlier: &Self, _found: &mut Vec<&'a Place>) {}
}
