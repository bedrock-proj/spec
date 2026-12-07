pub mod path;
pub mod referable;

use std::fmt::{self, Debug, Formatter};
use std::marker::PhantomData;

use derive_getters::Getters;
use derive_visitor::Drive;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::nothing::Nothing;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;
use crate::reference::path::Path;
use crate::reference::referable::Referable;

/// A place's value given by pointing at something that yields a `Target`. `Target` is a
/// declaration type, or `dyn Trait` for a place that takes anything implementing the trait.
#[derive(Drive, Getters)]
pub struct Reference<Target: ?Sized + 'static> {
    #[drive(skip)]
    path: Path,
    #[drive(skip)]
    place: Place,
    #[drive(skip)]
    #[getter(skip)]
    target: PhantomData<fn() -> Box<Target>>,
}

impl<Target: ?Sized + 'static> Debug for Reference<Target> {
    fn fmt(&self, formatter: &mut Formatter<'_>) -> fmt::Result {
        formatter
            .debug_struct("Reference")
            .field("path", &self.path)
            .field("place", &self.place)
            .finish()
    }
}

/// A place that takes anything implementing a trait holds only a reference.
impl<Target: ?Sized + 'static> FromYaml for Reference<Target> {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        Self::read_tagged(yaml, context)
            .or_else(|| Self::read_name_scalar(yaml, context))
            .unwrap_or_else(|| Err(Failure::at(yaml, context, Kind::ReferenceOnly).into()))
    }
}

impl<Target: ?Sized + 'static> Augmentable for Reference<Target> {
    type Addition = Nothing;
}

impl<Target: ?Sized + 'static> Referable for Reference<Target> {
    fn path(&self) -> Option<&Path> {
        Some(&self.path)
    }
}

impl<Target: ?Sized + 'static> Reference<Target> {
    /// Reads a `!ref` node. Nothing when the node has no tag.
    #[must_use]
    pub fn read_tagged(
        yaml: &MarkedYamlOwned,
        context: &Context,
    ) -> Option<Result<Self, Failures>> {
        match &yaml.data {
            saphyr::YamlDataOwned::Representation(text, _, Some(tag)) => {
                Some(if tag.handle == "!" && tag.suffix == "ref" {
                    Path::parse(text)
                        .map(|path| Self::new(path, context.place(yaml)))
                        .ok_or_else(|| Failure::at(yaml, context, Kind::Path(text.clone())).into())
                } else {
                    Err(Failure::at(
                        yaml,
                        context,
                        Kind::Tag(format!("{}{}", tag.handle, tag.suffix)),
                    )
                    .into())
                })
            }
            saphyr::YamlDataOwned::Tagged(..) => {
                Some(Err(
                    Failure::at(yaml, context, Kind::TaggedCollection).into()
                ))
            }
            _ => None,
        }
    }

    /// Reads a scalar without a tag as a name. Nothing when `yaml` is not such a scalar.
    #[must_use]
    pub fn read_name_scalar(
        yaml: &MarkedYamlOwned,
        context: &Context,
    ) -> Option<Result<Self, Failures>> {
        match &yaml.data {
            saphyr::YamlDataOwned::Representation(_, _, None) => {
                Some(Self::read_name(yaml, context))
            }
            _ => None,
        }
    }

    /// Reads a name: a scalar without a tag, under the context's base.
    ///
    /// # Errors
    /// When `yaml` is not an untagged scalar.
    pub fn read_name(yaml: &MarkedYamlOwned, context: &Context) -> Result<Self, Failures> {
        let (name, _) = context.untagged_scalar(yaml)?;
        let base = context.base().cloned().map(Box::new);
        Ok(Self::new(
            Path::Name {
                base,
                name: name.to_owned(),
            },
            context.place(yaml),
        ))
    }

    fn new(path: Path, place: Place) -> Self {
        Self {
            path,
            place,
            target: PhantomData,
        }
    }
}
