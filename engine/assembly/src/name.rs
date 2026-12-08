//! Each node resolves the names with no base its declarations hold (0090).

pub mod ea;
pub mod instruction;
pub mod memory;
pub mod names;
pub mod record;
pub mod register;
pub mod resolve_names;
pub mod table;

use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::reading::located::Located;
use bedrock_declaration::table::any_table::AnyTable;
use bedrock_isa::declaration::ea::profile::form::any_form::AnyForm;
use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;
use bedrock_isa::declaration::memory::page_table::PageTable as PageTableDeclaration;
use bedrock_isa::declaration::record::Record as RecordDeclaration;
use bedrock_isa::declaration::register::Register as RegisterDeclaration;

use crate::failure::Failure;
use crate::module::Module;
use crate::name::names::Names;
use crate::name::resolve_names::ResolveNames;
use crate::node::node::Node;
use crate::reference::scope::Scope;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;
use crate::tree::node_path::NodePath;
use crate::tree::target_paths::TargetPaths;

impl<'d> Assembled<'d> {
    /// Lets each node whose declarations hold names with no base resolve them (0090): each
    /// record first expands its slots of registers into a slot for each register, then each node
    /// fills its names. A name found nowhere is left to the check that every reference is filled.
    ///
    /// # Errors
    /// `Kind::Repeated` for a slot a record's slot of registers gives whose name the record
    /// has already, of any module, at the slot of registers; `Kind::OutOfScope` for a name its
    /// module does not see, at the name; and `Kind::AliasNotTable` for an alias whose operand
    /// has no field of kind `table` in a part of the instruction its module sees, at the alias.
    pub(crate) fn resolve_names(&mut self) -> Result<(), Failures<Failure>> {
        let mut failures = Failures::default();
        let expanded: Vec<_> = Lookup::<RecordDeclaration>::paths(self.target_paths())
            .all()
            .iter()
            .flat_map(|record| record.expand_slots(self))
            .collect();
        for (path, slot) in expanded {
            let place = slot.declaration().place();
            if let Err(kind) = self.insert_expanded_slot(path, slot) {
                failures.push(Failure::new(kind, Some(place.clone())));
            }
        }
        self.resolve_each::<dyn AnyInstruction>(&mut failures);
        self.resolve_each::<dyn AnyForm>(&mut failures);
        self.resolve_each::<dyn AnyTable>(&mut failures);
        self.resolve_each::<RegisterDeclaration>(&mut failures);
        self.resolve_each::<RecordDeclaration>(&mut failures);
        self.resolve_each::<PageTableDeclaration>(&mut failures);
        failures.into_result()
    }

    /// Lets each node of the kind found in the `Paths` of `Target` resolve its names.
    fn resolve_each<Target: ?Sized>(&self, failures: &mut Failures<Failure>)
    where
        TargetPaths<'d>: Lookup<Target>,
        <TargetPaths<'d> as Lookup<Target>>::Found: ResolveNames<'d>,
    {
        for node in Lookup::<Target>::paths(self.target_paths()).all() {
            node.resolve_names(self, failures);
        }
    }
}

/// Hands each declaration `node` keeps to `resolve`, with the names it holds found under the
/// node's path and seen from the declaration's module.
pub(crate) fn resolve_kept<'d, N: Node<'d>>(
    node: &N,
    assembled: &Assembled<'d>,
    failures: &mut Failures<Failure>,
    resolve: impl Fn(&'d N::Declaration, &mut Names<'_, 'd>),
) {
    resolve_added(
        node.path(),
        node.declarations().kept(),
        assembled,
        failures,
        resolve,
    );
}

/// Hands each part of the node at `path` to `resolve`, with the names it holds found under `path`
/// and seen from the part's module: a declaration it keeps, or an addition a later module writes
/// to it (0090).
pub(crate) fn resolve_added<'d, Part: ?Sized + 'd>(
    path: &NodePath,
    parts: &[(&'d Part, Module)],
    assembled: &Assembled<'d>,
    failures: &mut Failures<Failure>,
    resolve: impl Fn(&'d Part, &mut Names<'_, 'd>),
) {
    for &(part, module) in parts {
        let scope = Scope::of(module, assembled);
        resolve(part, &mut Names::of(assembled, &scope, path, failures));
    }
}
