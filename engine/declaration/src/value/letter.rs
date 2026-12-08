use bedrock_declaration::declaration;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::nothing::Nothing;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;

#[declaration(scalar)]
pub struct Letter {
    character: char,
}

impl Letter {
    /// A letter read at `place`: a scalar of its own, or its character in a bit pattern (0091).
    #[must_use]
    pub(crate) fn of(character: char, place: Place) -> Option<Self> {
        character
            .is_ascii_alphabetic()
            .then_some(Self { character, place })
    }
}

impl FromYaml for Letter {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let (text, _) = context.untagged_scalar(yaml)?;
        let mut characters = text.chars();
        let place = context.place(yaml);
        match (
            characters
                .next()
                .and_then(|character| Self::of(character, place)),
            characters.next(),
        ) {
            (Some(letter), None) => Ok(letter),
            _ => Err(Failure::at(yaml, context, Kind::Letter(text.to_owned())).into()),
        }
    }
}

impl Augmentable for Letter {
    type Addition = Nothing;
    type AdditionField = Option<Self::Addition>;
}
