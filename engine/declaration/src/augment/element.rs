use derive_visitor::Drive;
use saphyr::{MarkedYamlOwned, YamlDataOwned};

use crate::augment::declared::Declared;
use crate::augment::fragment::Fragment;
use crate::failure::failures::Failures;
use crate::reading::context::Context;
use crate::reading::fields::Fields;
use crate::reading::file::declaration::Declaration;
use crate::reading::from_fields::FromFields;
use crate::reading::from_yaml::FromYaml;

/// A collection item: a new item, or a fragment when it has `augments` (0071).
#[derive(Debug, Drive)]
pub enum Element<Item: Declared> {
    Item(Item),
    Fragment(Fragment<Item>),
}

impl<Item: Declared + FromYaml> FromYaml for Element<Item>
where
    Item::Addition: FromFields,
{
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        if matches!(yaml.data, YamlDataOwned::Mapping(_))
            && Fields::new(yaml, context)?.has("augments")
        {
            Fragment::read_yaml(yaml, context).map(Self::Fragment)
        } else {
            Item::read_yaml(yaml, context).map(Self::Item)
        }
    }
}

impl<Item: Declared + Declaration> Declaration for Element<Item>
where
    Item::Addition: FromFields,
{
    const FILE: &'static str = Item::FILE;
}
