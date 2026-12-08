//! The checks of the tree once every reference is filled.

pub mod descriptor_selector;
pub mod event_code_width;
pub mod field_value_width;
pub mod list_code;
pub mod range_order;
pub mod unresolved;

use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::layout::bit_layout::BitLayout as BitLayoutDeclaration;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::value::field_value::FieldValue;

use crate::failure::Failure;
use crate::failure::kind::Kind;
use crate::node::bit_layout::BitLayout;
use crate::node::member::Member;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;
use crate::tree::target_paths::TargetPaths;

impl<'d> Assembled<'d> {
    /// The number of bits of the layout field `field` is, written in place or named by a
    /// reference pass 2 filled: the bits of the joined pattern of its layout that write its letter
    /// (0048).
    ///
    /// # Panics
    /// When the joined pattern has more than `u32::MAX` bits.
    pub(crate) fn measure<LayoutKind: Declared>(
        &self,
        field: &LayoutField<LayoutKind>,
    ) -> Option<u32>
    where
        TargetPaths<'d>: Lookup<LayoutField<LayoutKind>, Found = Member<'d, LayoutField<LayoutKind>>>
            + Lookup<BitLayoutDeclaration<LayoutKind>, Found = BitLayout<'d, LayoutKind>>,
    {
        self.find_layout(field).map(|(_, bits)| bits)
    }

    /// The joined layout whose fields hold the layout field `field` is, written in place or named
    /// by a reference pass 2 filled, and the number of bits the field has in it (0048).
    ///
    /// # Panics
    /// When the joined pattern has more than `u32::MAX` bits.
    pub(crate) fn find_layout<LayoutKind: Declared>(
        &self,
        field: &LayoutField<LayoutKind>,
    ) -> Option<(&BitLayout<'d, LayoutKind>, u32)>
    where
        TargetPaths<'d>: Lookup<LayoutField<LayoutKind>, Found = Member<'d, LayoutField<LayoutKind>>>
            + Lookup<BitLayoutDeclaration<LayoutKind>, Found = BitLayout<'d, LayoutKind>>,
    {
        let field = match field {
            LayoutField::Literal(_) => field,
            LayoutField::Reference(reference) => {
                Lookup::<LayoutField<LayoutKind>>::paths(self.target_paths())
                    .found(reference.target()?)
                    .declaration()
            }
        };
        Lookup::<BitLayoutDeclaration<LayoutKind>>::paths(self.target_paths())
            .all()
            .iter()
            .find_map(|layout| layout.measure(field).map(|bits| (layout, bits)))
    }
}

/// Fails at the place of `value` when it does not fit in `bits` bits (0084).
pub(crate) fn check_fits(value: &FieldValue, bits: u32, failures: &mut Failures<Failure>) {
    let value_written = *value.value();
    if value_written
        .checked_shr(bits)
        .is_some_and(|high| high != 0)
    {
        failures.push(Failure::new(
            Kind::Width {
                value: value_written,
                bits,
            },
            Some(value.place().clone()),
        ));
    }
}
