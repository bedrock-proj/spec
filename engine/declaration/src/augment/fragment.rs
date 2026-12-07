use derive_getters::Getters;
use derive_visitor::Drive;
use saphyr::MarkedYamlOwned;

use crate::augment::declared::Declared;
use crate::failure::failures::Failures;
use crate::reading::context::Context;
use crate::reading::fields::Fields;
use crate::reading::file::declaration::Declaration;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;

/// An addition to an item of the base, which `augments` names (0071).
#[derive(Debug, Drive, Getters)]
pub struct Fragment<Item: Declared> {
    augments: Item,
    addition: Item::Addition,
}

impl<Item: Declared + FromYaml> FromFields for Fragment<Item>
where
    Item::Addition: FromFields,
{
    fn read_fields(
        fields: &mut Fields<'_>,
        context: &mut Context,
    ) -> Result<Option<Self>, Failures> {
        let Some(augments) = fields.take("augments") else {
            return Ok(None);
        };
        let mut failures = Failures::default();
        let augments = failures.keep(Item::read_yaml(augments, context));
        let addition = failures.keep(Item::Addition::read_required(fields, context));
        let (Some(augments), Some(addition)) = (augments, addition) else {
            return Err(failures);
        };
        Ok(Some(Self { augments, addition }))
    }
}

impl<Item: Declared + FromYaml> FromYaml for Fragment<Item>
where
    Item::Addition: FromFields,
{
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        Fields::read_record(yaml, context)
    }
}

impl<Item: Declared + Declaration> Declaration for Fragment<Item>
where
    Item::Addition: FromFields,
{
    const FILE: &'static str = Item::FILE;
}
