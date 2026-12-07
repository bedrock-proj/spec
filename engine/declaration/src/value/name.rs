use derive_getters::Getters;
use derive_visitor::Drive;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::nothing::Nothing;
use crate::failure::failures::Failures;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;

/// The name of a collection item: a key of the collection, not a reference.
#[derive(Debug, Drive, Getters)]
pub struct Name {
    #[drive(skip)]
    text: String,
}

impl FromYaml for Name {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let (text, _) = context.untagged_scalar(yaml)?;
        Ok(Self {
            text: text.to_owned(),
        })
    }
}

impl Augmentable for Name {
    type Addition = Nothing;
}
