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
use crate::value::letter::LetterLiteral;

#[declaration(scalar)]
pub struct BitPattern {
    bits: Vec<Bit>,
}

impl FromYaml for BitPatternLiteral {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let (text, _) = context.untagged_scalar(yaml)?;
        text.chars()
            .map(|character| match character {
                '0' => Ok(Bit::Zero),
                '1' => Ok(Bit::One),
                '_' => Ok(Bit::Blank),
                _ => LetterLiteral::of(character)
                    .map(Bit::Letter)
                    .ok_or_else(|| Failure::at(yaml, context, Kind::Bit(character)).into()),
            })
            .collect::<Result<_, Failures>>()
            .map(|bits| Self { bits })
    }
}

/// A fragment's pattern writes letters in the blank bits (0071).
impl Augmentable for BitPattern {
    type Addition = BitPattern;
}
