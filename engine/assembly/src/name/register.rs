//! A register's names: its encoding's keys, fields of its parent, and a template's placeholders,
//! ranges of its `array` (0090).

pub mod role_registers;

use bedrock_declaration::augment::element::Element;
use bedrock_declaration::collection::Directory;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reference::references::References;
use bedrock_declaration::set::range::Range;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Format as FormatText;
use bedrock_isa::declaration::register::Register as RegisterDeclaration;
use bedrock_isa::declaration::register::group::Group as GroupDeclaration;

use crate::failure::Failure;
use crate::name::resolve_kept;
use crate::name::resolve_names::ResolveNames;
use crate::node::keeps::Keeps;
use crate::node::register::Register;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;

/// The first register a declaration gives resolves its names, so a template's are resolved once
/// (0046).
impl<'d> ResolveNames<'d> for Register<'d> {
    fn resolve_names(&self, assembled: &Assembled<'d>, failures: &mut Failures<Failure>) {
        if !self.first() {
            return;
        }
        resolve_kept(self, assembled, failures, |declaration, names| {
            if let RegisterDeclaration::Literal(literal) = declaration {
                let mut parent = names.rebased(self.parent());
                literal.encoding().resolve_references(&mut parent);
                literal.encoding_base().resolve_references(&mut parent);
            }
            // A template's name, `R{n}`, is written in its group's list.
            if let Some(name) = self.find_template_name(declaration, assembled) {
                name.resolve_references(names);
            }
        });
    }
}

impl<'d> Register<'d> {
    /// The name with placeholders `declaration` is listed under in the group this register is
    /// a child of, in a declaration of the group or in an addition a later module writes to it.
    fn find_template_name(
        &self,
        declaration: &'d RegisterDeclaration,
        assembled: &Assembled<'d>,
    ) -> Option<&'d FormatText<Range<Integer>>> {
        let id = assembled.find::<GroupDeclaration>(self.parent().text())?;
        let group = Lookup::<GroupDeclaration>::paths(assembled.target_paths()).found(id);
        let declared = group
            .declarations()
            .kept()
            .iter()
            .filter_map(|&(group, _)| match group {
                GroupDeclaration::Literal(group) => Some(group.registers()),
                GroupDeclaration::Reference(_) => None,
            });
        let added = group
            .additions()
            .iter()
            .filter_map(|&(addition, _)| addition.registers().as_ref());
        declared.chain(added).flat_map(Directory::items).find_map(
            |(_, name, element)| match element {
                Element::Item(listed)
                    if std::ptr::eq::<RegisterDeclaration>(listed, declaration) =>
                {
                    Some(name)
                }
                _ => None,
            },
        )
    }
}
