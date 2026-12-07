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
    #[drive(skip)]
    value: bool,
}

impl FromYaml for BooleanLiteral {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        match context.untagged_scalar(yaml)? {
            ("true", ScalarStyle::Plain) => Ok(Self { value: true }),
            ("false", ScalarStyle::Plain) => Ok(Self { value: false }),
            (text, _) => Err(Failure::at(yaml, context, Kind::Boolean(text.to_owned())).into()),
        }
    }
}

impl Augmentable for Boolean {
    type Addition = Nothing;
}
