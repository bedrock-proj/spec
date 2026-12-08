//! The check that every range of names runs forward (D24).

pub mod reversed;

use bedrock_declaration::failure::failures::Failures;

use crate::check::range_order::reversed::Reversed;
use crate::failure::Failure;
use crate::tree::assembled::Assembled;

impl Assembled<'_> {
    /// Fails each range of names whose two ends are filled and whose start comes after its end in
    /// the order of what they name: a group's registers, a table's entries, a record's expanded
    /// slots. The base's declaration and each addition are walked once, as pass 2 walks them. A
    /// range with an end not yet filled is passed over, so this runs once after pass 2 and again
    /// after the nodes resolve their names.
    ///
    /// # Errors
    /// [`Kind::RangeOrder`](crate::failure::kind::Kind::RangeOrder) at each range that runs
    /// backward.
    pub(crate) fn check_range_order(&self) -> Result<(), Failures<Failure>> {
        let mut failures = Failures::default();
        for (_, declaration) in self.module_declarations() {
            declaration.resolve_references(&mut Reversed::of(&mut failures));
        }
        failures.into_result()
    }
}
