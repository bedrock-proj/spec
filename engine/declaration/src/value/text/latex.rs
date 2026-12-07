use bedrock_declaration::declaration;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::nothing::Nothing;
use crate::failure::failures::Failures;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;

#[declaration(scalar)]
pub struct Latex {
    #[drive(skip)]
    source: String,
}

impl FromYaml for LatexLiteral {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let (text, _) = context.untagged_scalar(yaml)?;
        Ok(Self {
            source: text.to_owned(),
        })
    }
}

impl Augmentable for Latex {
    type Addition = Nothing;
}
