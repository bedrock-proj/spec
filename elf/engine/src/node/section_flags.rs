use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::section_flags::SectionFlags as SectionFlagsDeclaration;
use bedrock_assembly::abi::child::child;

/// The section flags (`elf/section_flags`).
#[derive(Getters)]
pub struct SectionFlags<'d> {
    declaration: &'d SectionFlagsDeclaration,
    path: NodePath,
}

impl<'d> SectionFlags<'d> {
    #[must_use]
    pub fn of(declaration: &'d SectionFlagsDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(SectionFlags);
