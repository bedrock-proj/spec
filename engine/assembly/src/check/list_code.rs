//! The check that each code of a list's items fits in the field the list names (0085).

use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::set::Set;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_isa::declaration::cpuid::class::Class as CpuidClassDeclaration;
use bedrock_isa::declaration::cpuid::class::leaf::Leaf as LeafDeclaration;
use bedrock_isa::declaration::cpuid::class::leaf::index::Index as IndexDeclaration;
use bedrock_isa::declaration::event::class::Class as EventClassDeclaration;
use bedrock_isa::declaration::event::class::event::Event as EventDeclaration;
use bedrock_isa::declaration::event::frame_type::FrameType as FrameTypeDeclaration;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;

use crate::check::check_fits;
use crate::failure::Failure;
use crate::node::keeps::Keeps;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;

impl Assembled<'_> {
    /// Fails each code of an item that does not fit in the bits of the field its list names. The
    /// root holds the lists of event classes, CPUID classes and frame types; an event class holds
    /// the list of its events, a CPUID class that of its leaves, and a leaf that of its indices.
    /// An item a later module adds to a list goes into the field the list names, so each item is
    /// checked against the list of the node it is a child of.
    ///
    /// # Errors
    /// [`Kind::Width`](crate::failure::kind::Kind::Width) at each code that does not fit.
    ///
    /// # Panics
    /// When a layout's joined pattern has more than `u32::MAX` bits.
    pub(crate) fn check_list_codes(&self) -> Result<(), Failures<Failure>> {
        let mut failures = Failures::default();
        let paths = self.target_paths();
        for root in Lookup::<ModuleDeclaration>::paths(paths).all() {
            let module = root.declaration();
            let bits = self.measure(module.event_classes().field());
            for class in Lookup::<EventClassDeclaration>::paths(paths).all() {
                for &(class, _) in class.declarations().kept() {
                    check_codes(bits, [class.number()], &mut failures);
                }
            }
            let bits = self.measure(module.cpuid().field());
            for class in Lookup::<CpuidClassDeclaration>::paths(paths).all() {
                for &(class, _) in class.declarations().kept() {
                    check_codes(bits, [class.number()], &mut failures);
                }
            }
            let bits = self.measure(module.frame_types().field());
            for frame_type in Lookup::<FrameTypeDeclaration>::paths(paths).all() {
                for &(frame_type, _) in frame_type.declarations().kept() {
                    if let FrameTypeDeclaration::Literal(frame_type) = frame_type {
                        check_codes(bits, [frame_type.code()], &mut failures);
                    }
                }
            }
        }
        for event in Lookup::<EventDeclaration>::paths(paths).all() {
            let bits = self
                .find::<EventClassDeclaration>(event.parent().text())
                .map(|id| Lookup::<EventClassDeclaration>::paths(paths).found(id))
                .and_then(|class| class.declaration().events().as_ref())
                .and_then(|events| self.measure(events.field()));
            for &(event, _) in event.declarations().kept() {
                if let EventDeclaration::Literal(event) = event {
                    check_codes(bits, [event.selector()], &mut failures);
                }
            }
        }
        for leaf in Lookup::<LeafDeclaration>::paths(paths).all() {
            let bits = self
                .find::<CpuidClassDeclaration>(leaf.parent().text())
                .map(|id| Lookup::<CpuidClassDeclaration>::paths(paths).found(id))
                .and_then(|class| self.measure(class.declaration().leaves().field()));
            for &(leaf, _) in leaf.declarations().kept() {
                if let LeafDeclaration::Literal(leaf) = leaf {
                    check_codes(bits, [leaf.number()], &mut failures);
                }
            }
        }
        for index in Lookup::<IndexDeclaration>::paths(paths).all() {
            let bits = self
                .find::<LeafDeclaration>(index.parent().text())
                .map(|id| Lookup::<LeafDeclaration>::paths(paths).found(id))
                .and_then(|leaf| match leaf.declaration() {
                    LeafDeclaration::Literal(leaf) => leaf.indices().as_ref(),
                    LeafDeclaration::Reference(_) => None,
                })
                .and_then(|indices| self.measure(indices.field()));
            for &(index, _) in index.declarations().kept() {
                let mut numbers = Vec::new();
                collect(index.index(), &mut numbers);
                check_codes(bits, numbers, &mut failures);
            }
        }
        failures.into_result()
    }
}

/// Fails each of `codes` that does not fit in `bits`, when the field is found.
fn check_codes<'a>(
    bits: Option<u32>,
    codes: impl IntoIterator<Item = &'a FieldValue>,
    failures: &mut Failures<Failure>,
) {
    if let Some(bits) = bits {
        for code in codes {
            check_fits(code, bits, failures);
        }
    }
}

/// The values a set of numbers writes: each item, and each end of each range.
fn collect<'a>(set: &'a Set<FieldValue>, found: &mut Vec<&'a FieldValue>) {
    match set {
        Set::Item(value) => found.push(value),
        Set::Range(range) => found.extend(std::iter::once(range.start()).chain(range.end())),
        Set::List(sets, _) => sets.iter().for_each(|set| collect(set, found)),
    }
}
