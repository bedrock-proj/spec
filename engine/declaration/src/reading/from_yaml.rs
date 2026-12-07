use saphyr::MarkedYamlOwned;

use crate::failure::failures::Failures;
use crate::reading::context::Context;

/// Stage 2: a declaration type read from its YAML node.
pub trait FromYaml: Sized {
    /// # Errors
    /// Every failure in the node.
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures>;
}

/// A place that holds its type again, through a box.
impl<Item: FromYaml> FromYaml for Box<Item> {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        Item::read_yaml(yaml, context).map(Box::new)
    }
}
