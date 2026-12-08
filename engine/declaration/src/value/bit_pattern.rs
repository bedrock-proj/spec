pub mod bit;

use bedrock_declaration::declaration;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;
use crate::value::bit_pattern::bit::Bit;
use crate::value::letter::Letter;

#[declaration(scalar)]
pub struct BitPattern {
    bits: Vec<Bit>,
}

impl FromYaml for BitPattern {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let (text, _) = context.untagged_scalar(yaml)?;
        let spans = context.character_spans(yaml)?;
        let mut failures = Failures::default();
        let bits = text
            .chars()
            .zip(spans)
            .filter_map(|(character, span)| {
                let place = context.place_of(span);
                match character {
                    '0' => Some(Bit::Zero(place)),
                    '1' => Some(Bit::One(place)),
                    '_' => Some(Bit::Blank(place)),
                    _ => Letter::of(character, place.clone())
                        .map(Bit::Letter)
                        .or_else(|| {
                            failures.push(Failure::new(Kind::Bit(character), Some(place)));
                            None
                        }),
                }
            })
            .collect();
        failures.into_result().map(|()| Self {
            bits,
            place: context.place(yaml),
        })
    }
}

/// An addition's pattern writes letters in the blank bits (0071).
impl Augmentable for BitPattern {
    type Addition = BitPattern;
    type AdditionField = Option<Self::Addition>;
}
