use crate::augment::augmentable::Augmentable;
use crate::building::children::Children;
use crate::building::segments::Segments;
use crate::reading::fields::Fields;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;
use crate::reference::references::References;
use crate::{Context, Failure, Failures};
use saphyr::MarkedYamlOwned;

use crate::failure::kind::Kind;
use crate::failure::place::Place;
use crate::reading::located::Located;

#[derive(Debug)]
pub enum Nothing {}

impl FromYaml for Nothing {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        Err(Failure::at(yaml, context, Kind::AdditionValue).into())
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
        Err(Failure::at(fields.record(), context, Kind::AdditionValue).into())
    }
}

impl Augmentable for Nothing {
    type Addition = Nothing;
    type AdditionField = Option<Self::Addition>;
}

impl Located for Nothing {
    fn place(&self) -> &Place {
        match *self {}
    }
}

impl<'d, Builder> Children<'d, Builder> for Nothing {
    fn build_children(&'d self, _builder: &mut Builder, _at: &Segments<'d>) {
        match *self {}
    }
}

impl<Resolver> References<Resolver> for Nothing {
    fn resolve_references(&self, _resolver: &mut Resolver) {
        match *self {}
    }
}
