use bedrock_declaration::declaration;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::nothing::Nothing;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;

#[declaration(scalar)]
pub struct Letter {
    #[drive(skip)]
    character: char,
}

impl LetterLiteral {
    /// A letter of a bit pattern.
    #[must_use]
    pub(crate) fn of(character: char) -> Option<Self> {
        character
            .is_ascii_alphabetic()
            .then_some(Self { character })
    }
}

impl FromYaml for LetterLiteral {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let (text, _) = context.untagged_scalar(yaml)?;
        let mut characters = text.chars();
        match (characters.next().and_then(Self::of), characters.next()) {
            (Some(letter), None) => Ok(letter),
            _ => Err(Failure::at(yaml, context, Kind::Letter(text.to_owned())).into()),
        }
    }
}

impl Augmentable for Letter {
    type Addition = Nothing;
}
