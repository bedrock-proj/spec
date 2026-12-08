use saphyr::MarkedYamlOwned;

use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::reading::context::Context;

/// A field read from the names under its key, each with an item file the place names (0086).
pub trait FromNames: Sized {
    /// Whether a record that does not write the key is read as the record's addition (0092).
    const REQUIRED: bool = true;

    /// Reads the names in `yaml`, and the item of each from `<name>/<item>` beside the record's
    /// file.
    ///
    /// # Errors
    /// Every failure in the names and the item files.
    fn read_names(
        yaml: &MarkedYamlOwned,
        context: &mut Context,
        item: &str,
    ) -> Result<Self, Failures>;

    /// What the field is when its key is missing: a failure, unless the field is optional.
    ///
    /// # Errors
    /// That the key is missing.
    fn read_missing(
        key: &'static str,
        record: &MarkedYamlOwned,
        context: &Context,
    ) -> Result<Self, Failures> {
        Err(Failure::at(record, context, Kind::MissingKey(key)).into())
    }
}

impl<T: FromNames> FromNames for Option<T> {
    const REQUIRED: bool = false;

    fn read_names(
        yaml: &MarkedYamlOwned,
        context: &mut Context,
        item: &str,
    ) -> Result<Self, Failures> {
        T::read_names(yaml, context, item).map(Some)
    }

    fn read_missing(
        _key: &'static str,
        _record: &MarkedYamlOwned,
        _context: &Context,
    ) -> Result<Self, Failures> {
        Ok(None)
    }
}
