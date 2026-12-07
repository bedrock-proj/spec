use std::fs;
use std::path::{Path as FilePath, PathBuf};
use std::sync::Arc;

use miette::{NamedSource, SourceSpan};
use saphyr::{
    AnnotatedMappingOwned, AnnotatedSequenceOwned, MarkedYamlOwned, ScalarStyle, Tag,
    YamlDataOwned, YamlLoader,
};
use saphyr_parser::{Parser, Span};

use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::failure::kind::shape::Shape;
use crate::failure::place::Place;
use crate::reading::fields::Fields;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;
use crate::reference::path::Path;

#[cfg(feature = "read-log")]
thread_local! {
    /// The paths of the files read on this thread (0042).
    static READ_PATHS: std::cell::RefCell<Vec<PathBuf>> = const { std::cell::RefCell::new(Vec::new()) };
}

/// What reading one file knows: the file's text, its directory and the base of names.
#[derive(Debug)]
pub struct Context {
    source: NamedSource<Arc<str>>,
    text: Arc<str>,
    directory: PathBuf,
    base: Option<Path>,
}

impl Context {
    /// Reads `T` from the file at `path`.
    ///
    /// # Errors
    /// The failures of the file, at `asked_at` when the file cannot be read.
    pub fn read_file<T: FromYaml>(
        path: &FilePath,
        asked_at: Option<&Place>,
    ) -> Result<T, Failures> {
        let text: Arc<str> = match fs::read_to_string(path) {
            Ok(text) => text.into(),
            Err(error) => {
                return Err(Failure::new(
                    Kind::File(format!("{}: {error}", path.display())),
                    asked_at.cloned(),
                )
                .into());
            }
        };
        #[cfg(feature = "read-log")]
        READ_PATHS.with_borrow_mut(|paths| paths.push(path.to_path_buf()));
        let mut context = Self {
            source: NamedSource::new(path.display().to_string(), Arc::clone(&text)),
            text: Arc::clone(&text),
            directory: path
                .parent()
                .map_or_else(PathBuf::new, FilePath::to_path_buf),
            base: None,
        };
        let document = context.load()?;
        T::read_yaml(&document, &mut context)
    }

    /// Takes the paths of the files this thread has read so far, in the order read, so a test can
    /// check that each file is read once (0042).
    #[cfg(feature = "read-log")]
    #[must_use]
    pub fn take_read_paths() -> Vec<PathBuf> {
        READ_PATHS.with_borrow_mut(std::mem::take)
    }

    /// Reads a module root, a record of child files only, from `directory` (0045).
    ///
    /// # Errors
    /// The failures of its children.
    pub fn read_root<T: FromFields>(directory: &FilePath) -> Result<T, Failures> {
        let text: Arc<str> = Arc::from("");
        let mut context = Self {
            source: NamedSource::new(directory.display().to_string(), Arc::clone(&text)),
            text,
            directory: directory.to_path_buf(),
            base: None,
        };
        let root = MarkedYamlOwned {
            span: Span::default(),
            data: YamlDataOwned::Mapping(AnnotatedMappingOwned::default()),
        };
        Fields::read_record(&root, &mut context)
    }

    /// Reads `T` from the file at `path`, or nothing when there is no file.
    ///
    /// # Errors
    /// The failures of the file.
    pub fn read_optional_file<T: FromYaml>(
        path: &FilePath,
        asked_at: Option<&Place>,
    ) -> Result<Option<T>, Failures> {
        if path.is_file() {
            Self::read_file(path, asked_at).map(Some)
        } else {
            Ok(None)
        }
    }

    fn load(&self) -> Result<MarkedYamlOwned, Failures> {
        let mut loader: YamlLoader<MarkedYamlOwned> = YamlLoader::default();
        loader.early_parse(false);
        let mut parser = Parser::new_from_str(&self.text);
        if let Err(error) = parser.load(&mut loader, false) {
            let span = self.span_of(error.marker().index(), error.marker().index());
            let place = Place::new(self.source.clone(), span);
            return Err(Failure::new(Kind::Yaml(error.info().to_owned()), Some(place)).into());
        }
        loader.into_documents().into_iter().next().ok_or_else(|| {
            Failure::new(
                Kind::Empty,
                Some(Place::new(self.source.clone(), self.span_of(0, 0))),
            )
            .into()
        })
    }

    fn span_of(&self, start: usize, end: usize) -> SourceSpan {
        let byte = |index: usize| {
            self.text
                .char_indices()
                .nth(index)
                .map_or(self.text.len(), |(byte, _)| byte)
        };
        let start = byte(start);
        (start, byte(end).saturating_sub(start)).into()
    }

    #[must_use]
    pub fn place(&self, yaml: &MarkedYamlOwned) -> Place {
        Place::new(
            self.source.clone(),
            self.span_of(yaml.span.start.index(), yaml.span.end.index()),
        )
    }

    #[must_use]
    pub fn directory(&self) -> &FilePath {
        &self.directory
    }

    #[must_use]
    pub fn base(&self) -> Option<&Path> {
        self.base.as_ref()
    }

    /// Sets the base of names and returns the one it replaces.
    pub fn replace_base(&mut self, base: Option<Path>) -> Option<Path> {
        std::mem::replace(&mut self.base, base)
    }

    /// The text, style and tag of a scalar.
    ///
    /// # Errors
    /// When `yaml` is not a scalar.
    pub fn scalar<'y>(
        &self,
        yaml: &'y MarkedYamlOwned,
    ) -> Result<(&'y str, ScalarStyle, Option<&'y Tag>), Failures> {
        match &yaml.data {
            YamlDataOwned::Representation(text, style, tag) => Ok((text, *style, tag.as_ref())),
            _ => Err(self.shape_failure(yaml, Shape::Scalar)),
        }
    }

    /// The text of a scalar without a tag.
    ///
    /// # Errors
    /// When `yaml` is not a scalar or has a tag.
    pub fn untagged_scalar<'y>(
        &self,
        yaml: &'y MarkedYamlOwned,
    ) -> Result<(&'y str, ScalarStyle), Failures> {
        match self.scalar(yaml)? {
            (text, style, None) => Ok((text, style)),
            (_, _, Some(tag)) => Err(Failure::at(
                yaml,
                self,
                Kind::Tag(format!("{}{}", tag.handle, tag.suffix)),
            )
            .into()),
        }
    }

    /// # Errors
    /// When `yaml` is not a mapping.
    pub fn mapping<'y>(
        &self,
        yaml: &'y MarkedYamlOwned,
    ) -> Result<&'y AnnotatedMappingOwned<MarkedYamlOwned>, Failures> {
        match &yaml.data {
            YamlDataOwned::Mapping(mapping) => Ok(mapping),
            _ => Err(self.shape_failure(yaml, Shape::Mapping)),
        }
    }

    /// # Errors
    /// When `yaml` is not a sequence.
    pub fn sequence<'y>(
        &self,
        yaml: &'y MarkedYamlOwned,
    ) -> Result<&'y AnnotatedSequenceOwned<MarkedYamlOwned>, Failures> {
        match &yaml.data {
            YamlDataOwned::Sequence(sequence) => Ok(sequence),
            _ => Err(self.shape_failure(yaml, Shape::Sequence)),
        }
    }

    fn shape_failure(&self, yaml: &MarkedYamlOwned, shape: Shape) -> Failures {
        let kind = match &yaml.data {
            YamlDataOwned::Tagged(..) => Kind::TaggedCollection,
            YamlDataOwned::Alias(_) => Kind::Alias,
            _ => Kind::Shape(shape),
        };
        Failure::at(yaml, self, kind).into()
    }
}
