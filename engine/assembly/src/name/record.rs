//! A record's names: its presence fields' `slots`, slots of the record once its slots of
//! registers are expanded, a slot for each register, in its declarations and in each addition
//! a later module writes to it, seen from the module that writes them (0014, 0090).

pub mod slot_names;

use bedrock_declaration::augment::element::Element;
use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::reference::references::References;
use bedrock_declaration::set::Set;
use bedrock_isa::declaration::record::layout_slot::Kind as SlotKind;
use bedrock_isa::declaration::record::{Record as RecordDeclaration, Slot, SlotLiteral};
use bedrock_isa::declaration::register::Register as RegisterDeclaration;

use crate::failure::Failure;
use crate::module::Module;
use crate::name::names::Names;
use crate::name::record::slot_names::SlotNames;
use crate::name::resolve_names::ResolveNames;
use crate::node::keeps::Keeps;
use crate::node::member::Member;
use crate::node::node::Node;
use crate::node::record::Record;
use crate::node::register::Register;
use crate::reference::scope::Scope;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;

/// A record resolves the names of its presence fields' `slots`, each found among its expanded
/// slots alone (0014). No other name with no base in a record names anything under it, so any
/// other is left to the check that every reference is filled.
impl<'d> ResolveNames<'d> for Record<'d> {
    fn resolve_names(&self, assembled: &Assembled<'d>, failures: &mut Failures<Failure>) {
        for (slots, module) in self.slot_lists() {
            let scope = Scope::of(module, assembled);
            let mut names = SlotNames::of(
                Names::of(assembled, &scope, self.path(), failures),
                self.path(),
            );
            for slot in slots.items() {
                let Element::Item(Slot::Literal(SlotLiteral::Layout(layout))) = slot else {
                    continue;
                };
                for field in layout.layout().fields().items().values() {
                    if let Element::Item(LayoutField::Literal(field)) = field
                        && let Some(SlotKind::Presence(presence)) = field.kind()
                    {
                        presence.slots().resolve_references(&mut names);
                    }
                }
            }
        }
    }
}

impl<'d> Record<'d> {
    /// Expands its slots of registers, in the declarations it keeps and then in its additions,
    /// into the slots they give: for each register of a slot's set, a slot named as the register,
    /// `<record>#<register>`, that is the slot of registers, of the module that writes it. A
    /// register written in place, not named, gives none.
    #[must_use]
    pub fn expand_slots(&self, assembled: &Assembled<'d>) -> Vec<(String, Member<'d, Slot>)> {
        let mut expanded = Vec::new();
        for (slots, module) in self.slot_lists() {
            for slot in slots.items() {
                let Element::Item(slot @ Slot::Literal(SlotLiteral::Registers(registers))) = slot
                else {
                    continue;
                };
                for register in registers_of(registers.registers(), assembled) {
                    expanded.push((
                        self.path().member(register.name()),
                        Member::of(slot, self.path().clone(), module),
                    ));
                }
            }
        }
        expanded
    }

    /// The slots of each declaration it keeps and then of each addition, with the module that
    /// writes them, in record order.
    fn slot_lists(&self) -> Vec<(&'d OrderedList<Slot>, Module)> {
        let declared =
            self.declarations().kept().iter().filter_map(
                |&(declaration, module)| match declaration {
                    RecordDeclaration::Literal(literal) => Some((literal.slots(), module)),
                    RecordDeclaration::Reference(_) => None,
                },
            );
        let added = self
            .additions()
            .iter()
            .filter_map(|&(addition, module)| Some((addition.slots().as_ref()?, module)));
        declared.chain(added).collect()
    }
}

/// The register nodes `set` names, in its order: a range's are those of the start's parent from
/// the start to the end, or to the parent's last register when it has none, in the order they
/// were built in.
fn registers_of<'a, 'd>(
    set: &Set<RegisterDeclaration>,
    assembled: &'a Assembled<'d>,
) -> Vec<&'a Register<'d>> {
    match set {
        Set::Item(register) => Register::find_named(register, assembled)
            .into_iter()
            .collect(),
        Set::Range(range) => {
            let RegisterDeclaration::Reference(start) = range.start() else {
                return Vec::new();
            };
            let Some(start) = start.target() else {
                return Vec::new();
            };
            let end = match range.end() {
                Some(RegisterDeclaration::Reference(end)) => end.target(),
                Some(RegisterDeclaration::Literal(_)) => return Vec::new(),
                None => None,
            };
            let registers = Lookup::<RegisterDeclaration>::paths(assembled.target_paths()).all();
            let first = start.index() as usize;
            let last = end.map_or(registers.len() - 1, |end| end.index() as usize);
            let parent = registers[first].parent();
            registers
                .get(first..=last)
                .unwrap_or_default()
                .iter()
                .filter(|register| register.parent() == parent)
                .collect()
        }
        Set::List(sets, _) => sets
            .iter()
            .flat_map(|set| registers_of(set, assembled))
            .collect(),
    }
}
