use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::augment::element::Element;
use bedrock_declaration::augment::nothing::Nothing;
use bedrock_declaration::collection::List;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::value::bit_pattern::BitPattern;
use bedrock_declaration::value::bit_pattern::bit::Bit;
use derive_getters::Getters;

use crate::module::Module;

/// A layout joined from each module that writes one at its path (0048, 0092): each module's
/// pattern and fields, in module order, whether read as a layout or as an addition. It is found at
/// the path of what holds it: a register's at the register's, a slot's at the slot's
/// (`isa/event/frame#FRAME_CONTROL`).
#[derive(Getters)]
pub struct BitLayout<'d, Kind: Declared = Nothing> {
    /// Each pattern, with its module.
    patterns: Vec<(&'d BitPattern, Module)>,
    /// Each list of fields, with its module.
    field_lists: Vec<(&'d List<LayoutField<Kind>>, Module)>,
}

impl<'d, Kind: Declared> BitLayout<'d, Kind> {
    /// The layout of the module that writes one at its path first.
    #[must_use]
    pub fn of(
        pattern: &'d BitPattern,
        fields: &'d List<LayoutField<Kind>>,
        module: Module,
    ) -> Self {
        Self {
            patterns: vec![(pattern, module)],
            field_lists: vec![(fields, module)],
        }
    }

    /// Keeps what a later module writes, after what is kept.
    pub fn join(
        &mut self,
        pattern: Option<&'d BitPattern>,
        fields: Option<&'d List<LayoutField<Kind>>>,
        module: Module,
    ) {
        self.patterns
            .extend(pattern.map(|pattern| (pattern, module)));
        self.field_lists
            .extend(fields.map(|fields| (fields, module)));
    }

    /// Whether `module` wrote a part of it.
    #[must_use]
    pub fn writes(&self, module: Module) -> bool {
        self.patterns.iter().any(|&(_, written)| written == module)
            || self
                .field_lists
                .iter()
                .any(|&(_, written)| written == module)
    }

    /// The joined pattern: each bit of the first pattern, and where it leaves `_`, the letter a
    /// later pattern writes there.
    #[must_use]
    pub fn pattern(&self) -> Vec<&'d Bit> {
        let mut patterns = self.patterns.iter().map(|&(pattern, _)| pattern);
        let mut bits: Vec<&'d Bit> = patterns
            .next()
            .map_or_default(|first| first.bits().iter().collect());
        for later in patterns {
            for (bit, written) in bits.iter_mut().zip(later.bits()) {
                if matches!(written, Bit::Letter(_)) && matches!(bit, Bit::Blank(_)) {
                    *bit = written;
                }
            }
        }
        bits
    }

    /// The number of bits `field` has in the joined pattern, the bits that write its letter, when
    /// it is one of the joined fields.
    ///
    /// # Panics
    /// When the joined pattern has more than `u32::MAX` bits.
    #[must_use]
    pub fn measure(&self, field: &LayoutField<Kind>) -> Option<u32> {
        let LayoutField::Literal(literal) = field else {
            return None;
        };
        if !self
            .fields()
            .iter()
            .any(|&(_, joined)| std::ptr::eq(joined, field))
        {
            return None;
        }
        let letter = literal.letter().character();
        let bits = self
            .pattern()
            .iter()
            .filter(|bit| matches!(bit, Bit::Letter(written) if written.character() == letter))
            .count();
        Some(narrow_width(bits))
    }

    /// The number of bits of the joined pattern.
    ///
    /// # Panics
    /// When the joined pattern has more than `u32::MAX` bits.
    #[must_use]
    pub fn width(&self) -> u32 {
        narrow_width(self.pattern().len())
    }

    /// The joined fields, by name, in module order. An addition to a field adds no field.
    #[must_use]
    pub fn fields(&self) -> Vec<(&'d str, &'d LayoutField<Kind>)> {
        self.field_lists
            .iter()
            .flat_map(|&(fields, _)| fields.items())
            .filter_map(|(name, element)| match element {
                Element::Item(field) => Some((name.text().as_str(), field)),
                Element::Addition(_) => None,
            })
            .collect()
    }
}

/// A number of bits of a pattern, as a field's width is written.
fn narrow_width(bits: usize) -> u32 {
    u32::try_from(bits).expect("a pattern has fewer than 2^32 bits")
}
