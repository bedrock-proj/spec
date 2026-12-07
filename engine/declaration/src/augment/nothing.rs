use derive_visitor::Drive;

use crate::augment::augmentable::Augmentable;
use crate::reading::fields::Fields;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;
use crate::{Context, Failure, Failures};
use saphyr::MarkedYamlOwned;

use crate::failure::kind::Kind;

#[derive(Debug, Drive)]
pub enum Nothing {}

impl FromYaml for Nothing {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        Err(Failure::at(yaml, context, Kind::FragmentValue).into())
    }
}

impl FromFields for Nothing {
    fn read_fields(
        _fields: &mut Fields<'_>,
        _context: &mut Context,
    ) -> Result<Option<Self>, Failures> {
        Ok(None)
    }

    fn read_required(fields: &mut Fields<'_>, context: &mut Context) -> Result<Self, Failures> {
        Err(Failure::at(fields.record(), context, Kind::FragmentValue).into())
    }
}

impl Augmentable for Nothing {
    type Addition = Nothing;
}
