use saphyr::MarkedYamlOwned;

use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::reading::context::Context;
use crate::reading::file::from_names::FromNames;
use crate::reading::from_fields::FromFields;
use crate::reading::from_key::FromKey;

/// The keys of one mapping, each taken at most once by the record that reads it.
#[derive(Debug)]
pub struct Fields<'y> {
    record: &'y MarkedYamlOwned,
    entries: Vec<(&'y str, &'y MarkedYamlOwned, &'y MarkedYamlOwned, bool)>,
}

impl<'y> Fields<'y> {
    /// # Errors
    /// When `record` is not a mapping or a key is not a scalar.
    pub fn new(record: &'y MarkedYamlOwned, context: &Context) -> Result<Self, Failures> {
        let mapping = context.mapping(record)?;
        let mut failures = Failures::default();
        let mut entries = Vec::with_capacity(mapping.len());
        for (key, value) in mapping {
            if let Some((name, _)) = failures.keep(context.untagged_scalar(key)) {
                entries.push((name, key, value, false));
            }
        }
        failures.into_result()?;
        Ok(Self { record, entries })
    }

    #[must_use]
    pub fn record(&self) -> &'y MarkedYamlOwned {
        self.record
    }

    #[must_use]
    pub fn has(&self, key: &str) -> bool {
        self.entries.iter().any(|(name, ..)| *name == key)
    }

    /// The value of `key` if no part took it, left for a part to take.
    #[must_use]
    pub fn peek(&self, key: &str) -> Option<&'y MarkedYamlOwned> {
        self.entries
            .iter()
            .find(|(name, .., taken)| *name == key && !*taken)
            .map(|(_, _, value, _)| *value)
    }

    /// The value of `key`, which no other part takes after this.
    pub fn take(&mut self, key: &str) -> Option<&'y MarkedYamlOwned> {
        self.entries
            .iter_mut()
            .find(|(name, .., taken)| *name == key && !*taken)
            .map(|(_, _, value, taken)| {
                *taken = true;
                *value
            })
    }

    /// Reads the field of `key`.
    ///
    /// # Errors
    /// When its value fails, or it is required and missing.
    pub fn read<T: FromKey>(
        &mut self,
        key: &'static str,
        context: &mut Context,
    ) -> Result<T, Failures> {
        let value = self.take(key);
        T::read_key(value, key, self.record, context)
    }

    /// Reads the names under `key`, each with the item file `item` (0086).
    ///
    /// # Errors
    /// When its names or their items fail, or the key is missing.
    pub fn read_names<T: FromNames>(
        &mut self,
        key: &'static str,
        item: &str,
        context: &mut Context,
    ) -> Result<T, Failures> {
        match self.take(key) {
            Some(value) => T::read_names(value, context, item),
            None => T::read_missing(key, self.record, context),
        }
    }

    /// Which of `keys` the mapping `yaml` writes: `None` when it is no mapping or writes none.
    ///
    /// # Errors
    /// When it writes several.
    pub fn find_marking_key(
        yaml: &MarkedYamlOwned,
        context: &Context,
        keys: &[&'static str],
    ) -> Result<Option<usize>, Failures> {
        let Ok(mapping) = context.mapping(yaml) else {
            return Ok(None);
        };
        let written: Vec<usize> = (0..keys.len())
            .filter(|&index| {
                mapping.keys().any(|key| {
                    context
                        .untagged_scalar(key)
                        .is_ok_and(|(name, _)| name == keys[index])
                })
            })
            .collect();
        match written.as_slice() {
            [] => Ok(None),
            [index] => Ok(Some(*index)),
            _ => Err(Failure::at(
                yaml,
                context,
                Kind::Branches(
                    written
                        .iter()
                        .map(|&index| keys[index].to_owned())
                        .collect(),
                ),
            )
            .into()),
        }
    }

    /// Reads a record that is the whole of `yaml`.
    ///
    /// # Errors
    /// Every failure of the record and every key it does not take.
    pub fn read_record<T: FromFields>(
        yaml: &'y MarkedYamlOwned,
        context: &mut Context,
    ) -> Result<T, Failures> {
        let mut fields = Self::new(yaml, context)?;
        let value = T::read_required(&mut fields, context);
        fields.finish_with(value, context)
    }

    /// Reads a record whose branch the word of `tag` chooses.
    ///
    /// # Errors
    /// Every failure of the record, every key it does not take, or that `tag` is missing.
    pub fn read_tagged_record<T: FromFields>(
        yaml: &'y MarkedYamlOwned,
        context: &mut Context,
        tag: &'static str,
    ) -> Result<T, Failures> {
        let mut fields = Self::new(yaml, context)?;
        let value = match T::read_fields(&mut fields, context) {
            Ok(Some(value)) => Ok(value),
            Ok(None) => Err(Failure::at(yaml, context, Kind::MissingKey(tag)).into()),
            Err(failures) => Err(failures),
        };
        fields.finish_with(value, context)
    }

    /// `value`, with a failure for every key no part took.
    ///
    /// # Errors
    /// The failures of `value` and of the keys left.
    pub fn finish_with<T>(
        self,
        value: Result<T, Failures>,
        context: &Context,
    ) -> Result<T, Failures> {
        let mut failures = Failures::default();
        let value = failures.keep(value);
        failures.keep(self.finish(context));
        match value {
            Some(value) if failures.is_empty() => Ok(value),
            _ => Err(failures),
        }
    }

    /// Fails on every key that no part took.
    ///
    /// # Errors
    /// One failure for each key left.
    pub fn finish(self, context: &Context) -> Result<(), Failures> {
        let mut failures = Failures::default();
        for (name, key, _, taken) in self.entries {
            if !taken {
                failures.push(Failure::at(key, context, Kind::UnknownKey(name.to_owned())));
            }
        }
        failures.into_result()
    }
}
