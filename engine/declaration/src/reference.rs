pub mod emptier;
pub mod fill;
pub mod id;
pub mod path;
pub mod referable;
pub mod references;
pub mod resolve;

use std::cell::Cell;
use std::fmt::{self, Debug, Formatter};

use derive_getters::Getters;
use saphyr::MarkedYamlOwned;

use crate::augment::augmentable::Augmentable;
use crate::augment::nothing::Nothing;
use crate::augment::repeats::Repeats;
use crate::building::children::Children;
use crate::building::segments::Segments;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;
use crate::reading::located::Located;
use crate::reference::fill::Fill;
use crate::reference::id::Id;
use crate::reference::path::Path;
use crate::reference::referable::Referable;
use crate::reference::references::References;
use crate::reference::resolve::Resolve;

/// A place's value given by pointing at something that yields a `Target`. `Target` is a
/// declaration type, or `dyn Trait` for a place that takes anything implementing the trait.
/// Its target is filled by one build of a tree and emptied before the next (0046).
#[derive(Getters)]
pub struct Reference<Target: ?Sized + 'static> {
    path: Path,
    place: Place,
    #[getter(skip)]
    target: Cell<Option<Id<Target>>>,
}

impl<Target: ?Sized + 'static> Debug for Reference<Target> {
    fn fmt(&self, formatter: &mut Formatter<'_>) -> fmt::Result {
        formatter
            .debug_struct("Reference")
            .field("path", &self.path)
            .field("place", &self.place)
            .field("target", &self.target.get())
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

impl<Target: ?Sized + 'static> Located for Reference<Target> {
    fn place(&self) -> &Place {
        &self.place
    }
}

impl<Target: ?Sized + 'static> Augmentable for Reference<Target> {
    type Addition = Nothing;
    type AdditionField = Option<Self::Addition>;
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
        Path::read_tagged(yaml, context)
            .map(|path| path.map(|path| Self::new(path, context.place(yaml))))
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

    /// The target pass 2 filled, if it has.
    #[must_use]
    pub fn target(&self) -> Option<Id<Target>> {
        self.target.get()
    }

    /// Fills the target. A build visits a reference once, after emptying it, so it is never
    /// filled twice in one build.
    ///
    /// # Panics
    /// When the reference is already filled.
    pub fn fill(&self, id: Id<Target>) {
        assert!(self.target.get().is_none(), "a reference is filled once");
        self.target.set(Some(id));
    }

    /// Empties the target, for a build to fill it again. Only an [`Emptier`] calls it, and an
    /// emptier is handed only a declaration borrowed as `&mut` (0046).
    ///
    /// [`Emptier`]: crate::reference::emptier::Emptier
    pub(crate) fn empty(&self) {
        self.target.set(None);
    }

    /// What the target is in `tree`.
    ///
    /// # Panics
    /// When the reference is not filled.
    pub fn resolve<'t, Tree: Resolve<Target>>(&self, tree: &'t Tree) -> &'t Tree::Found {
        tree.found(self.target().expect("the reference is filled"))
    }

    fn new(path: Path, place: Place) -> Self {
        Self {
            path,
            place,
            target: Cell::new(None),
        }
    }
}

/// A reference is filled by pass 2; pass 1 walks nothing in it.
impl<'d, Builder, Target: ?Sized + 'static> Children<'d, Builder> for Reference<Target> {
    fn build_children(&'d self, _builder: &mut Builder, _at: &Segments<'d>) {}
}

/// A reference is handed to the resolver; its target type needs no walk, only a `Fill`.
impl<Resolver: Fill<Target>, Target: ?Sized + 'static> References<Resolver> for Reference<Target> {
    fn resolve_references(&self, resolver: &mut Resolver) {
        resolver.fill(self);
    }
}

/// A value: written twice when both write it.
impl<Target: ?Sized + 'static> Repeats for Reference<Target> {
    fn find_repeated<'a>(&'a self, _earlier: &Self, found: &mut Vec<&'a Place>) {
        crate::augment::repeats::find_value(self, found);
    }
}
