//! An instruction's names: its operands' names and widths, its flags letters and its aliases'
//! values, in each part of it, the declaration and each addition, seen from the part's module
//! (0090).

pub mod any_instruction_names;
pub mod instruction_names;
pub mod keys_names;

use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reference::references::References;
use bedrock_declaration::table::any_field::AnyField;
use bedrock_isa::declaration::instruction::operand::Operand;

use crate::failure::Failure;
use crate::failure::kind::Kind;
use crate::module::Module;
use crate::name::instruction::instruction_names::InstructionNames;
use crate::name::names::Names;
use crate::name::resolve_names::ResolveNames;
use crate::node::instruction::Instruction;
use crate::node::keeps::Keeps;
use crate::node::node::Node;
use crate::reference::scope::Scope;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;

impl<'d> ResolveNames<'d> for Instruction<'d> {
    fn resolve_names(&self, assembled: &Assembled<'d>, failures: &mut Failures<Failure>) {
        let parts: Vec<(&'d dyn InstructionNames<'d>, Module)> = self
            .declarations()
            .kept()
            .iter()
            .map(|&(declaration, module)| (declaration as &'d dyn InstructionNames<'d>, module))
            .chain(self.additions().iter().copied())
            .collect();
        // Every part's names first, so the operand of each part's form fields is filled before
        // any alias looks for its table.
        for &(part, module) in &parts {
            let scope = Scope::of(module, assembled);
            part.resolve_part_names(&mut Names::of(assembled, &scope, self.path(), failures));
        }
        // An alias's value is an entry of the table the field of kind `table` of its operand
        // uses, in a part whose module the alias's module sees (D11, 0043).
        for &(part, module) in &parts {
            let scope = Scope::of(module, assembled);
            let mut names = Names::of(assembled, &scope, self.path(), failures);
            for alias in part.list_aliases() {
                let Operand::Reference(operand) = alias.operand() else {
                    continue;
                };
                let Some(operand) = operand.target() else {
                    continue;
                };
                let Some(field) = parts
                    .iter()
                    .filter(|&&(_, seen)| scope.sees(seen))
                    .find_map(|&(part, _)| part.find_table_field(operand))
                else {
                    names.fail(Kind::AliasNotTable, alias.place());
                    continue;
                };
                let holder = Lookup::<dyn AnyField>::paths(assembled.target_paths())
                    .found(field)
                    .holder();
                alias.value().resolve_references(&mut names.rebased(holder));
            }
        }
    }
}
