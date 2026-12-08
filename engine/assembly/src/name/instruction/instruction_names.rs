use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::augment::element::Element;
use bedrock_declaration::collection::{List as ListCollection, Map as MapCollection, OrderedList};
use bedrock_declaration::reference::id::Id;
use bedrock_declaration::reference::references::References;
use bedrock_declaration::table::any_field::AnyField;
use bedrock_isa::declaration::instruction::alias::Alias;
use bedrock_isa::declaration::instruction::form::field::Field;
use bedrock_isa::declaration::instruction::operand::Operand;
use bedrock_isa::declaration::instruction::{
    Instruction as InstructionDeclaration, InstructionAddition,
};

use crate::name::instruction::keys_names::KeysNames;
use crate::name::names::Names;
use crate::node::node::Node;
use crate::node::register::Register;
use crate::node::register::role::Role;

/// A part of an instruction, as its node keeps it: the declaration of the module that declares
/// it, or an addition a later module writes to it (0048, 0090). Each part's names are seen from
/// its own module; an alias's operand is the instruction's, so the table its value names is found
/// in the form fields of the parts whose module the alias's module sees (0043).
pub trait InstructionNames<'d> {
    /// Hands to `names`, whose holder is the instruction's node, each name the part holds that
    /// it resolves alone: its operands' names and widths and, in the declaration, the flags
    /// letters, in the layout of the register the role node names `flags`, and those of the keys
    /// its module adds.
    fn resolve_part_names(&self, names: &mut Names<'_, 'd>);

    /// Lists the aliases of the part.
    fn list_aliases(&self) -> Vec<&Alias>;

    /// The table field the first form field of `operand` of kind `table` in the part uses.
    fn find_table_field(&self, operand: Id<Operand>) -> Option<Id<dyn AnyField>>;
}

impl<'d, Payload, Keys> InstructionNames<'d> for InstructionDeclaration<Payload, Keys>
where
    Payload: Declared,
    Keys: Declared + KeysNames<'d>,
    Self: for<'a> References<Names<'a, 'd>>,
{
    fn resolve_part_names(&self, names: &mut Names<'_, 'd>) {
        // The operands' names and widths: members of the instruction.
        self.resolve_references(names);
        let assembled = names.assembled();
        if let Some(flags) = self.flags()
            && let Some(register) = Role::find(assembled)
                .and_then(Role::flags)
                .and_then(|register| Register::find_named(register, assembled))
        {
            flags.resolve_references(&mut names.rebased(register.path()));
        }
        self.keys().resolve_keys_names(names);
    }

    fn list_aliases(&self) -> Vec<&Alias> {
        self.aliases().iter().flat_map(alias_items).collect()
    }

    fn find_table_field(&self, operand: Id<Operand>) -> Option<Id<dyn AnyField>> {
        self.forms()
            .items()
            .iter()
            .filter_map(|form| match form {
                Element::Item(form) => form.fields().as_ref(),
                Element::Addition(form) => form.fields().as_ref(),
            })
            .find_map(|fields| table_field_of(fields, operand))
    }
}

/// An addition's flags and keys add no letter (their additions are `Nothing`); its new operands,
/// forms and aliases are the instruction's.
impl<'d, Payload, Keys> InstructionNames<'d> for InstructionAddition<Payload, Keys>
where
    Payload: Declared,
    Keys: Declared,
    Self: for<'a> References<Names<'a, 'd>>,
{
    fn resolve_part_names(&self, names: &mut Names<'_, 'd>) {
        self.resolve_references(names);
    }

    fn list_aliases(&self) -> Vec<&Alias> {
        self.aliases().iter().flat_map(alias_items).collect()
    }

    fn find_table_field(&self, operand: Id<Operand>) -> Option<Id<dyn AnyField>> {
        self.forms()
            .iter()
            .flat_map(OrderedList::items)
            .filter_map(|form| match form {
                Element::Item(form) => form.fields().as_ref(),
                Element::Addition(form) => form.fields().as_ref(),
            })
            .find_map(|fields| table_field_of(fields, operand))
    }
}

/// The aliases of a list that are items; an addition to an alias adds no name (its operand's and
/// value's additions are `Nothing`).
fn alias_items(aliases: &ListCollection<Alias>) -> impl Iterator<Item = &Alias> {
    aliases.items().values().filter_map(|alias| match alias {
        Element::Item(alias) => Some(alias),
        Element::Addition(_) => None,
    })
}

/// The table field the field of kind `table` among `fields` whose operand is `operand` uses.
fn table_field_of(fields: &MapCollection<Field>, operand: Id<Operand>) -> Option<Id<dyn AnyField>> {
    fields.items().iter().find_map(|(_, field)| match field {
        Element::Item(Field::Table(field))
            if matches!(
                field.operand(),
                Some(Operand::Reference(named)) if named.target() == Some(operand)
            ) =>
        {
            field.table().target()
        }
        _ => None,
    })
}
