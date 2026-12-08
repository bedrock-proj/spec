use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::reading::context::Context;
use crate::reading::fields::Fields;

/// A record read from keys of a mapping it shares: a flattened part, or a collection item.
pub trait FromFields: Sized {
    /// Nothing when none of its keys is there.
    ///
    /// # Errors
    /// Every failure in its keys.
    fn read_fields(
        fields: &mut Fields<'_>,
        context: &mut Context,
    ) -> Result<Option<Self>, Failures>;

    /// # Errors
    /// Every failure in its keys, or that it is missing.
    fn read_required(fields: &mut Fields<'_>, context: &mut Context) -> Result<Self, Failures> {
        match Self::read_fields(fields, context)? {
            Some(value) => Ok(value),
            None => Err(Failure::at(fields.record(), context, Kind::MissingPart).into()),
        }
    }

    /// Whether `fields` write every key this type requires: an item that does is read as the
    /// type, and any other as its addition (0092). What it writes wrongly is left to reading.
    #[must_use]
    fn writes_required(_fields: &Fields<'_>, _context: &Context) -> bool {
        true
    }
}

impl FromFields for () {
    fn read_fields(
        _fields: &mut Fields<'_>,
        _context: &mut Context,
    ) -> Result<Option<Self>, Failures> {
        Ok(Some(()))
    }
}

/// An optional part requires nothing.
impl<T: FromFields> FromFields for Option<T> {
    fn read_fields(
        fields: &mut Fields<'_>,
        context: &mut Context,
    ) -> Result<Option<Self>, Failures> {
        T::read_fields(fields, context).map(Some)
    }
}
