//! The check that each page table descriptor's `selector` fits in its layout's field of kind
//! `selector`, in the page table's declarations and in its additions (0085).

use bedrock_declaration::augment::element::Element;
use bedrock_declaration::collection::Map as MapCollection;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_isa::declaration::memory::page_table::PageTable as PageTableDeclaration;
use bedrock_isa::declaration::memory::page_table::descriptor::Descriptor;
use bedrock_isa::declaration::memory::page_table::descriptor::Kind as DescriptorKind;

use crate::check::check_fits;
use crate::failure::Failure;
use crate::node::keeps::Keeps;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;

impl Assembled<'_> {
    /// Fails each descriptor whose `selector` does not fit in the bits of the field of its own
    /// layout whose kind is `selector`: a descriptor of a module that declares the page table, or
    /// of an addition a later module writes to it (0071).
    ///
    /// # Errors
    /// [`Kind::Width`](crate::failure::kind::Kind::Width) at each selector that does not fit.
    ///
    /// # Panics
    /// When a layout's joined pattern has more than `u32::MAX` bits.
    pub(crate) fn check_descriptor_selectors(&self) -> Result<(), Failures<Failure>> {
        let mut failures = Failures::default();
        for page_table in Lookup::<PageTableDeclaration>::paths(self.target_paths()).all() {
            for &(declaration, _) in page_table.declarations().kept() {
                self.check_selectors(declaration.descriptors(), &mut failures);
            }
            for &(addition, _) in page_table.additions() {
                if let Some(descriptors) = addition.descriptors() {
                    self.check_selectors(descriptors, &mut failures);
                }
            }
        }
        failures.into_result()
    }

    /// Fails each descriptor of `descriptors` whose `selector` does not fit in its layout's field
    /// of kind `selector`.
    fn check_selectors(
        &self,
        descriptors: &MapCollection<Descriptor>,
        failures: &mut Failures<Failure>,
    ) {
        for (_, element) in descriptors.items() {
            let Element::Item(descriptor) = element else {
                continue;
            };
            let selector =
                descriptor.layout().fields().items().iter().find_map(
                    |(_, element)| match element {
                        Element::Item(field @ LayoutField::Literal(literal))
                            if matches!(literal.kind(), Some(DescriptorKind::Selector(_))) =>
                        {
                            Some(field)
                        }
                        _ => None,
                    },
                );
            if let Some(bits) = selector.and_then(|field| self.measure(field)) {
                check_fits(descriptor.selector(), bits, failures);
            }
        }
    }
}
