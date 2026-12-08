use bedrock_declaration::declaration;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::nothing::Nothing;
use crate::failure::failures::Failures;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;

/// Assembly statements, kept as written; nothing in them is resolved yet (0017).
#[declaration(scalar)]
pub struct Assembly {
    source: String,
}

impl FromYaml for Assembly {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let (text, _) = context.untagged_scalar(yaml)?;
        Ok(Self {
            source: text.to_owned(),
            place: context.place(yaml),
        })
    }
}

impl Augmentable for Assembly {
    type Addition = Nothing;
    type AdditionField = Option<Self::Addition>;
}
