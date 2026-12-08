use bedrock_declaration::declaration;
use saphyr::{MarkedYamlOwned, ScalarStyle};

use crate::augment::augmentable::Augmentable;
use crate::augment::nothing::Nothing;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;

#[declaration(scalar)]
pub struct Boolean {
    value: bool,
}

impl FromYaml for Boolean {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let value = match context.untagged_scalar(yaml)? {
            ("true", ScalarStyle::Plain) => true,
            ("false", ScalarStyle::Plain) => false,
            (text, _) => {
                return Err(Failure::at(yaml, context, Kind::Boolean(text.to_owned())).into());
            }
        };
        Ok(Self {
            value,
            place: context.place(yaml),
        })
    }
}

impl Augmentable for Boolean {
    type Addition = Nothing;
    type AdditionField = Option<Self::Addition>;
}
