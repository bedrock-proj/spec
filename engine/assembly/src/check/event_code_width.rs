//! The check that the frame's event code field is as wide as the format whose field the list of
//! event classes names (0085).

use bedrock_declaration::augment::element::Element;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::reading::located::Located;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;
use bedrock_isa::declaration::record::layout_slot::Kind as SlotKind;
use bedrock_isa::declaration::record::{Record as RecordDeclaration, Slot, SlotLiteral};

use crate::failure::Failure;
use crate::failure::kind::Kind;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;

impl Assembled<'_> {
    /// Fails each field of kind `event_code` of the frame's slots whose number of bits is not the
    /// width of the pattern of the format whose field the list of event classes names. The root
    /// holds both, its `frame` and its `event_classes` (0085); no path is written here.
    ///
    /// # Errors
    /// [`Kind::EventCodeWidth`] at each event code field of another width, with the format's.
    ///
    /// # Panics
    /// When a layout's joined pattern has more than `u32::MAX` bits.
    pub(crate) fn check_event_code_width(&self) -> Result<(), Failures<Failure>> {
        let mut failures = Failures::default();
        for root in Lookup::<ModuleDeclaration>::paths(self.target_paths()).all() {
            let module = root.declaration();
            let Some((format, _)) = self.find_layout(module.event_classes().field()) else {
                continue;
            };
            let width = format.width();
            let RecordDeclaration::Literal(frame) = module.frame() else {
                continue;
            };
            for element in frame.slots().items() {
                let Element::Item(Slot::Literal(SlotLiteral::Layout(slot))) = element else {
                    continue;
                };
                for (_, element) in slot.layout().fields().items() {
                    if let Element::Item(field @ LayoutField::Literal(literal)) = element
                        && matches!(literal.kind(), Some(SlotKind::EventCode(_)))
                        && self.measure(field).is_some_and(|bits| bits != width)
                    {
                        failures.push(Failure::new(
                            Kind::EventCodeWidth { bits: width },
                            Some(field.place().clone()),
                        ));
                    }
                }
            }
        }
        failures.into_result()
    }
}
