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
pub struct Integer {
    value: u64,
}

impl FromYaml for Integer {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        read_number(yaml, context).map(|value| Self {
            value,
            place: context.place(yaml),
        })
    }
}

/// Reads a plain decimal, `0x` or `0b` number.
pub(crate) fn read_number(yaml: &MarkedYamlOwned, context: &Context) -> Result<u64, Failures> {
    let (text, style) = context.untagged_scalar(yaml)?;
    let value = if style == ScalarStyle::Plain {
        if let Some(digits) = text.strip_prefix("0x") {
            u64::from_str_radix(digits, 16).ok()
        } else if let Some(digits) = text.strip_prefix("0b") {
            u64::from_str_radix(digits, 2).ok()
        } else if text.bytes().all(|byte| byte.is_ascii_digit()) {
            text.parse().ok()
        } else {
            None
        }
    } else {
        None
    };
    value.ok_or_else(|| Failure::at(yaml, context, Kind::Integer(text.to_owned())).into())
}

impl Augmentable for Integer {
    type Addition = Nothing;
    type AdditionField = Option<Self::Addition>;
}
