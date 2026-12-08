use saphyr::MarkedYamlOwned;

use crate::failure::failures::Failures;
use crate::reading::context::Context;

/// Stage 2: a declaration type read from its YAML node.
pub trait FromYaml: Sized {
    /// # Errors
    /// Every failure in the node.
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures>;

    /// Whether `yaml` writes every key this type requires: an item that does is read as the
    /// type, and any other as its addition (0092). A value, which has no keys, always does; what
    /// it writes wrongly is left to reading.
    #[must_use]
    fn writes_required(_yaml: &MarkedYamlOwned, _context: &Context) -> bool {
        true
    }
}

/// A place that holds its type again, through a box.
impl<Item: FromYaml> FromYaml for Box<Item> {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        Item::read_yaml(yaml, context).map(Box::new)
    }

    fn writes_required(yaml: &MarkedYamlOwned, context: &Context) -> bool {
        Item::writes_required(yaml, context)
    }
}
