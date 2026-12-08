use crate::augment::declared::Declared;
use crate::map::Map;
use crate::reading::located::Located;
use crate::table::field::Field;
use crate::value::field_value::FieldValue;

/// An entry of a table. A place that takes an entry of any table holds `Reference<dyn Entry>`.
pub trait Entry: Located {
    /// The code its encoding gives each field of its table (0079): its `encoding`, when it is
    /// written in place.
    fn codes(&self) -> Option<&Map<Field<Self>, FieldValue>>
    where
        Self: Declared + Sized;
}
