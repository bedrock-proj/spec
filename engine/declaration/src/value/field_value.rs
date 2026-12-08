use bedrock_declaration::declaration;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::nothing::Nothing;
use crate::failure::failures::Failures;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;
use crate::value::integer::read_number;

/// A value of one field, written as a plain decimal, `0x` or `0b` number. The field it goes into
/// gives its width (0084).
#[declaration(scalar)]
pub struct FieldValue {
    value: u64,
}

impl FromYaml for FieldValue {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        read_number(yaml, context).map(|value| Self {
            value,
            place: context.place(yaml),
        })
    }
}

impl Augmentable for FieldValue {
    type Addition = Nothing;
    type AdditionField = Option<Self::Addition>;
}
