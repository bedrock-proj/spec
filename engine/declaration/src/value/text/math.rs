use bedrock_declaration::declaration;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::nothing::Nothing;
use crate::failure::failures::Failures;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;

#[declaration(scalar)]
pub struct Math {
    #[drive(skip)]
    source: String,
}

impl FromYaml for MathLiteral {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let (text, _) = context.untagged_scalar(yaml)?;
        Ok(Self {
            source: text.to_owned(),
        })
    }
}

impl Augmentable for Math {
    type Addition = Nothing;
}
