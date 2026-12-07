pub mod part;

use derive_visitor::Drive;
use saphyr::{MarkedYamlOwned, ScalarStyle, YamlDataOwned};

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::nothing::Nothing;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;
use crate::value::text::format::part::Part;

/// Text with `{name}` placeholders (0064).
#[derive(Debug, Drive)]
pub struct Format<Item: Declared> {
    parts: Vec<Part<Item>>,
}

impl<Item: Declared + FromYaml> FromYaml for Format<Item> {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let (text, _) = context.untagged_scalar(yaml)?;
        let mut failures = Failures::default();
        let mut parts = Vec::new();
        let mut rest = text;
        while let Some(open) = rest.find('{') {
            if open > 0 {
                parts.push(Part::Text(rest[..open].to_owned()));
            }
            let Some(close) = rest[open..].find('}') else {
                return Err(Failure::at(yaml, context, Kind::Placeholder).into());
            };
            let name = MarkedYamlOwned {
                span: yaml.span,
                data: YamlDataOwned::Representation(
                    rest[open + 1..open + close].to_owned(),
                    ScalarStyle::Plain,
                    None,
                ),
            };
            if let Some(item) = failures.keep(Item::read_yaml(&name, context)) {
                parts.push(Part::Placeholder(item));
            }
            rest = &rest[open + close + 1..];
        }
        if !rest.is_empty() {
            parts.push(Part::Text(rest.to_owned()));
        }
        failures.into_result().map(|()| Self { parts })
    }
}

impl<Item: Declared> Augmentable for Format<Item> {
    type Addition = Nothing;
}
