use saphyr::{MarkedYamlOwned, YamlDataOwned};

use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::reading::context::Context;
use crate::reference::path::parsed::Parsed;

pub mod parsed;

/// Where a reference points, as the YAML writes it.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Path {
    /// `isa/…`, `elf/…` or `c/abi/…`, with an optional `#member`.
    Absolute(String),
    /// `./…`, under the base its place names.
    Relative { base: Box<Path>, path: String },
    /// A name without a path, looked up under `base` or where its place says.
    Name {
        base: Option<Box<Path>>,
        name: String,
    },
}

impl Path {
    /// The path of a `!ref` scalar, or nothing when the text is not one.
    #[must_use]
    pub fn parse(text: &str) -> Option<Parsed> {
        if let Some(rest) = text.strip_prefix("./") {
            return (!rest.is_empty()).then(|| Parsed::Relative(rest.to_owned()));
        }
        ["isa/", "elf/", "c/abi/"]
            .iter()
            .any(|root| text.strip_prefix(root).is_some_and(|rest| !rest.is_empty()))
            .then(|| Parsed::Absolute(Self::Absolute(text.to_owned())))
    }

    /// The path a `!ref` node writes, a relative one under the base its place names. Nothing
    /// when the node has no tag.
    #[must_use]
    pub fn read_tagged(
        yaml: &MarkedYamlOwned,
        context: &Context,
    ) -> Option<Result<Self, Failures>> {
        match &yaml.data {
            YamlDataOwned::Representation(text, _, Some(tag)) => {
                Some(if tag.handle == "!" && tag.suffix == "ref" {
                    Self::read_text(text, yaml, context)
                } else {
                    Err(Failure::at(
                        yaml,
                        context,
                        Kind::Tag(format!("{}{}", tag.handle, tag.suffix)),
                    )
                    .into())
                })
            }
            YamlDataOwned::Tagged(..) => {
                Some(Err(
                    Failure::at(yaml, context, Kind::TaggedCollection).into()
                ))
            }
            _ => None,
        }
    }

    fn read_text(text: &str, yaml: &MarkedYamlOwned, context: &Context) -> Result<Self, Failures> {
        match Self::parse(text) {
            Some(Parsed::Absolute(path)) => Ok(path),
            Some(Parsed::Relative(path)) => {
                let base = context
                    .base()
                    .cloned()
                    .ok_or_else(|| Failure::at(yaml, context, Kind::RelativeWithoutBase))?;
                Ok(Self::Relative {
                    base: Box::new(base),
                    path,
                })
            }
            None => Err(Failure::at(yaml, context, Kind::Path(text.to_owned())).into()),
        }
    }
}
