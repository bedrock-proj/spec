use saphyr::MarkedYamlOwned;

use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;

/// A record field read from the value of its key, which may be missing.
pub trait FromKey: Sized {
    /// Whether a record that does not write the key is read as the record's addition (0092).
    const REQUIRED: bool = true;

    /// # Errors
    /// When the value fails, or the key is missing and the field is required.
    fn read_key(
        value: Option<&MarkedYamlOwned>,
        key: &'static str,
        record: &MarkedYamlOwned,
        context: &mut Context,
    ) -> Result<Self, Failures>;
}

impl<T: FromYaml> FromKey for T {
    fn read_key(
        value: Option<&MarkedYamlOwned>,
        key: &'static str,
        record: &MarkedYamlOwned,
        context: &mut Context,
    ) -> Result<Self, Failures> {
        match value {
            Some(value) => T::read_yaml(value, context),
            None => Err(Failure::at(record, context, Kind::MissingKey(key)).into()),
        }
    }
}

impl<T: FromYaml> FromKey for Option<T> {
    const REQUIRED: bool = false;

    fn read_key(
        value: Option<&MarkedYamlOwned>,
        _key: &'static str,
        _record: &MarkedYamlOwned,
        context: &mut Context,
    ) -> Result<Self, Failures> {
        value.map(|value| T::read_yaml(value, context)).transpose()
    }
}
