use std::collections::HashSet;

use bedrock_cfi::declaration::landing::Landing as LandingDeclaration;
use bedrock_declaration::augment::augmentable::Augmentable;
use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::augment::element::Element;
use bedrock_declaration::augment::repeats::Repeats;
use bedrock_declaration::building::adds::Adds;
use bedrock_declaration::building::build::Build;
use bedrock_declaration::building::children::Children;
use bedrock_declaration::building::members::Members;
use bedrock_declaration::building::segments::Segments;
use bedrock_declaration::building::skips_absent::SkipsAbsent;
use bedrock_declaration::collection::{List, Map};
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::failure::place::Place;
use bedrock_declaration::layout::bit_layout::{
    BitLayout as BitLayoutDeclaration, BitLayoutAddition,
};
use bedrock_declaration::layout::enumerated_value::EnumeratedValue;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::reading::located::Located;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::reference::id::Id;
use bedrock_declaration::reference::path::Path as ReferencePath;
use bedrock_declaration::set::Set;
use bedrock_declaration::set::range::Range;
use bedrock_declaration::table::any_field::AnyField;
use bedrock_declaration::table::any_table::AnyTable;
use bedrock_declaration::table::entry::Entry;
use bedrock_declaration::table::field::Field as TableField;
use bedrock_declaration::table::{Table as TableDeclaration, TableAddition};
use bedrock_declaration::value::bit_pattern::BitPattern;
use bedrock_declaration::value::bit_pattern::bit::Bit;
use bedrock_declaration::value::integer::Integer;
use bedrock_fp::declaration::float_condition::FloatCondition;
use bedrock_fp::declaration::register::role::Role as FpRoleDeclaration;
use bedrock_fp::declaration::size::Size as FpSize;
use bedrock_isa::declaration::condition_code::ConditionCode;
use bedrock_isa::declaration::control_registers::ControlRegisters as ControlRegistersDeclaration;
use bedrock_isa::declaration::cpuid::class::Class as CpuidClassDeclaration;
use bedrock_isa::declaration::cpuid::class::leaf::Leaf as LeafDeclaration;
use bedrock_isa::declaration::cpuid::class::leaf::index::Index as IndexDeclaration;
use bedrock_isa::declaration::data_format::Format as FormatDeclaration;
use bedrock_isa::declaration::ea::profile::Profile as ProfileDeclaration;
use bedrock_isa::declaration::ea::profile::any_profile::AnyProfile;
use bedrock_isa::declaration::ea::profile::form::Form as FormDeclaration;
use bedrock_isa::declaration::ea::profile::form::any_form::AnyForm;
use bedrock_isa::declaration::ea::profile::form::field::Field as EaField;
use bedrock_isa::declaration::event::class::Class as EventClassDeclaration;
use bedrock_isa::declaration::event::class::event::Event as EventDeclaration;
use bedrock_isa::declaration::event::error_code::ErrorCode as ErrorCodeDeclaration;
use bedrock_isa::declaration::event::frame_type::FrameType as FrameTypeDeclaration;
use bedrock_isa::declaration::extension::Extension as ExtensionDeclaration;
use bedrock_isa::declaration::instruction::Instruction as InstructionDeclaration;
use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;
use bedrock_isa::declaration::instruction::operand::Operand;
use bedrock_isa::declaration::instruction::operand::width::Width;
use bedrock_isa::declaration::memory::memory_order::MemoryOrder;
use bedrock_isa::declaration::memory::page_table::descriptor::Descriptor;
use bedrock_isa::declaration::memory::page_table::linear_address::field::Field as LinearAddressField;
use bedrock_isa::declaration::memory::page_table::{
    PageTable as PageTableDeclaration, PageTableAddition,
};
use bedrock_isa::declaration::module::Module as ModuleDeclaration;
use bedrock_isa::declaration::opcode_space::OpcodeSpace as OpcodeSpaceDeclaration;
use bedrock_isa::declaration::opcode_space::space::Space;
use bedrock_isa::declaration::record::described_slot::DescribedSlot;
use bedrock_isa::declaration::record::{
    Record as RecordDeclaration, RecordAddition, Slot, SlotLiteral,
};
use bedrock_isa::declaration::register::Register as RegisterDeclaration;
use bedrock_isa::declaration::register::group::{Group as GroupDeclaration, GroupAddition};
use bedrock_isa::declaration::register::role::Role as RoleDeclaration;
use bedrock_isa::declaration::register::role::any_role::AnyRole;
use bedrock_isa::declaration::size::Size;
use bedrock_isa::declaration::size::any_size::AnySize;
use bedrock_isa::declaration::trigger::Trigger as TriggerDeclaration;
use bedrock_isa::declaration::trigger::slot::Slot as TriggerSlot;
use derive_getters::Getters;

use crate::addition::Addition;
use crate::check::field_value_width::any_table_codes::AnyTableCodes;
use crate::check::field_value_width::table_codes::TableCodes;
use crate::extension_module::ExtensionModule;
use crate::failure::Failure;
use crate::failure::kind::Kind;
use crate::module::Module;
use crate::name::ea::profile::form::any_form_names::AnyFormNames;
use crate::name::ea::profile::form::form_names::FormNames;
use crate::name::instruction::any_instruction_names::AnyInstructionNames;
use crate::name::instruction::instruction_names::InstructionNames;
use crate::node::bit_layout::BitLayout;
use crate::node::control_registers::ControlRegisters;
use crate::node::cpuid::class::Class as CpuidClass;
use crate::node::cpuid::class::leaf::Leaf;
use crate::node::cpuid::class::leaf::index::Index;
use crate::node::data_format::Format;
use crate::node::ea::profile::Profile;
use crate::node::ea::profile::form::Form;
use crate::node::event::class::Class as EventClass;
use crate::node::event::class::event::Event;
use crate::node::event::error_code::ErrorCode;
use crate::node::event::frame_type::FrameType;
use crate::node::extension::Extension;
use crate::node::instruction::Instruction;
use crate::node::keeps::Keeps;
use crate::node::landing::Landing;
use crate::node::member::Member;
use crate::node::memory::page_table::PageTable;
use crate::node::node::Node;
use crate::node::opcode_space::OpcodeSpace;
use crate::node::record::Record;
use crate::node::register::Register;
use crate::node::register::group::Group;
use crate::node::register::role::Role;
use crate::node::table::Table;
use crate::node::trigger::Trigger;
use crate::tree::lookup::Lookup;
use crate::tree::module_order::ModuleOrder;
use crate::tree::node_path::NodePath;
use crate::tree::target_paths::TargetPaths;

/// Pass 1's result: a node for each child a declaration reads, and each node and member in the
/// `Paths` of the target types it is (0043, 0049, 0089).
#[derive(Getters)]
pub struct Assembled<'d> {
    /// The module whose declarations are being built.
    #[getter(skip)]
    module: Module,
    target_paths: TargetPaths<'d>,
    /// The path and place of each collection item read as an addition, in module order, to check
    /// once every module is joined that a module declares its path (0092).
    #[getter(skip)]
    additions: Vec<(String, &'d Place)>,
    /// The items of the base's extension list, with their paths, until each is paired.
    #[getter(skip)]
    listed: Vec<(&'d ExtensionDeclaration, Segments<'d>)>,
    #[getter(skip)]
    failures: Failures<Failure>,
    /// The modules each extension's `depends` names, by the extension's place in the module
    /// order; a path no extension has names none.
    module_dependencies: Vec<Vec<Module>>,
}

impl<'d> Assembled<'d> {
    /// Builds the nodes of the base, from the root `isa`, and of each addition, paired by name
    /// with the item of the base's list of extensions that has the same name, in `depends` order,
    /// also from `isa`: the declarations of several modules at one path join (0048, 0092).
    ///
    /// # Errors
    /// Three steps, each of which, when it fails, stops the next: the base is built (a path it
    /// declares twice, a value it writes twice); the additions are paired and ordered (a listed
    /// extension without an addition, an addition without a listed extension, a `depends`
    /// cycle); each addition is built (a path one module declares twice, a value two modules
    /// write, a bit of a layout a later module cannot write). Whichever step stops, an addition
    /// walked so far at a path no module declares fails too.
    pub fn of(
        base: &'d ModuleDeclaration,
        additions: Vec<Addition<'d>>,
    ) -> Result<Self, Failures<Failure>> {
        let mut assembled = Self {
            module: Module::Base,
            target_paths: TargetPaths::default(),
            additions: Vec::new(),
            listed: Vec::new(),
            failures: Failures::default(),
            module_dependencies: Vec::new(),
        };
        assembled.build(base, Segments::root("isa"));
        assembled.join(additions);
        assembled.check_additions();
        std::mem::take(&mut assembled.failures)
            .into_result()
            .map(|()| assembled)
    }

    /// The extensions' nodes, in module order: the extension at `n` gives `Module::Extension(n)`
    /// to what its addition declares. The nodes themselves are the base's (0043).
    #[must_use]
    pub fn extensions(&self) -> &[Extension<'d>] {
        Lookup::<ExtensionDeclaration>::paths(&self.target_paths).all()
    }

    /// Each module's declaration with its module, in module order: the base's, then each
    /// extension's addition. Pass 2 and the checks that walk every reference walk each of these
    /// once, with a walker of its own (0046).
    pub(crate) fn module_declarations(
        &self,
    ) -> impl Iterator<Item = (Module, &'d dyn ExtensionModule<'d>)> + '_ {
        let base = Lookup::<ModuleDeclaration>::paths(&self.target_paths)
            .all()
            .iter()
            .map(|root| {
                let declaration: &'d dyn ExtensionModule<'d> = root.declaration();
                (root.module(), declaration)
            });
        let additions = self
            .extensions()
            .iter()
            .enumerate()
            .map(|(number, extension)| (Module::Extension(number), extension.addition()));
        base.chain(additions)
    }

    /// Pairs each listed extension with the addition of its name, orders them by `depends`, and
    /// builds the extension nodes and the children of the additions in that order (0043). Each
    /// step that fails collects its failures and stops the next.
    fn join(&mut self, additions: Vec<Addition<'d>>) {
        if !self.failures.is_empty() {
            return;
        }
        let listed = std::mem::take(&mut self.listed);
        let mut free: Vec<Option<Addition<'d>>> = additions.into_iter().map(Some).collect();
        let mut paired: Vec<Option<Addition<'d>>> = listed
            .iter()
            .map(|(_, at)| {
                free.iter_mut()
                    .find(|addition| {
                        addition
                            .as_ref()
                            .is_some_and(|addition| Some(addition.name()) == at.last())
                    })
                    .and_then(Option::take)
            })
            .collect();
        for ((declaration, _), pair) in listed.iter().zip(&paired) {
            if pair.is_none() {
                self.failures.push(Failure::new(
                    Kind::NoAddition,
                    Some(declaration.place().clone()),
                ));
            }
        }
        for addition in free.iter().flatten() {
            self.failures.push(Failure::new(
                Kind::Unpaired(addition.name().to_owned()),
                None,
            ));
        }
        if !self.failures.is_empty() {
            return;
        }
        // What each listed extension depends on: the list index of the extension a `depends`
        // reference writes the path of, with the reference. A path no extension has is left to
        // the resolver.
        let depends: Vec<Vec<(usize, &'d Reference<ExtensionDeclaration>)>> = listed
            .iter()
            .map(|(declaration, _)| {
                dependencies(declaration)
                    .into_iter()
                    .filter_map(|reference| {
                        let ReferencePath::Absolute(text) = reference.path() else {
                            return None;
                        };
                        let index = listed.iter().position(|(_, at)| at.text() == *text)?;
                        Some((index, reference))
                    })
                    .collect()
            })
            .collect();
        let indices: Vec<Vec<usize>> = depends
            .iter()
            .map(|needed| needed.iter().map(|&(index, _)| index).collect())
            .collect();
        let order = match ModuleOrder::of(&indices) {
            Ok(order) => order,
            Err(cycle) => {
                for &index in &cycle {
                    let place = depends[index]
                        .iter()
                        .find(|(needed, _)| cycle.contains(needed))
                        .map(|(_, reference)| reference.place().clone());
                    self.failures.push(Failure::new(Kind::Cycle, place));
                }
                return;
            }
        };
        let mut number_of = vec![0; listed.len()];
        for (number, &index) in order.order().iter().enumerate() {
            number_of[index] = number;
        }
        self.module_dependencies = order
            .order()
            .iter()
            .map(|&index| {
                depends[index]
                    .iter()
                    .map(|&(needed, _)| Module::Extension(number_of[needed]))
                    .collect()
            })
            .collect();
        for (number, &index) in order.order().iter().enumerate() {
            let (declaration, at) = &listed[index];
            let addition = paired[index]
                .take()
                .expect("every listed extension is paired");
            let module = addition.into_module();
            // The extension node is an item of the base's list, so it is the base's; what its
            // addition declares is the extension's, numbered by its place in the module order,
            // and found under `isa` as the base's is (0043, 0092).
            self.module = Module::Base;
            self.insert_node(
                Extension::of(declaration, module, NodePath::of(at), self.module),
                at,
                declaration.place(),
            );
            self.module = Module::Extension(number);
            module.build_children(self, &Segments::root("isa"));
        }
        self.module = Module::Base;
    }

    /// The `Id` of the node or member of type `Target` at `path`.
    #[must_use]
    pub fn find<Target: ?Sized>(&self, path: &str) -> Option<Id<Target>>
    where
        TargetPaths<'d>: Lookup<Target>,
    {
        self.target_paths.paths().find(path)
    }

    /// Puts `found`, from the module being built, at `path` in the `Paths` of `Target`, where an
    /// earlier module's declaration there joins it (0092); a path the module has there already is
    /// a failure at `place`, the place of the declaration that repeats it (0091).
    fn insert<Target: ?Sized + 'd>(
        &mut self,
        path: String,
        found: <TargetPaths<'d> as Lookup<Target>>::Found,
        place: Option<&Place>,
    ) -> Option<Id<Target>>
    where
        TargetPaths<'d>: Lookup<Target>,
        <TargetPaths<'d> as Lookup<Target>>::Found: Keeps<'d>,
    {
        self.target_paths
            .insert::<Target>(path, found, self.module)
            .map_err(|kind| self.failures.push(Failure::new(kind, place.cloned())))
            .ok()
    }

    /// Fails each value the declaration last kept at `id` in the `Paths` of its type, the one of
    /// the module being built, writes that an earlier module's there writes too (0092). Only a
    /// type the `Paths` holds as itself is compared: what a node kind holds as a trait object may
    /// be of several types.
    fn compare<Target: Repeats + 'd>(&mut self, id: Id<Target>, path: &str)
    where
        TargetPaths<'d>: Lookup<Target>,
        <TargetPaths<'d> as Lookup<Target>>::Found: Keeps<'d, Declaration = Target>,
    {
        let kept = Lookup::<Target>::paths(&self.target_paths)
            .found(id)
            .declarations()
            .kept();
        let Some((&(later, _), earlier)) = kept.split_last() else {
            return;
        };
        let mut found = Vec::new();
        for &(earlier, _) in earlier {
            later.find_repeated(earlier, &mut found);
        }
        // A value several earlier modules write fails once, at the later module's place.
        let mut failed: Vec<&Place> = Vec::new();
        found.retain(|&place| {
            let first = !failed.iter().any(|&kept| std::ptr::eq(kept, place));
            failed.push(place);
            first
        });
        for place in found {
            self.failures.push(Failure::new(
                Kind::Repeated(path.to_owned()),
                Some(place.clone()),
            ));
        }
    }

    /// Fails at the first addition's place each path at which there are only additions, once
    /// every module is joined (0092).
    fn check_additions(&mut self) {
        let mut checked = HashSet::new();
        for (path, place) in &self.additions {
            if !self.target_paths.every_path().contains_key(path) && checked.insert(path) {
                self.failures
                    .push(Failure::new(Kind::NoTarget, Some((*place).clone())));
            }
        }
    }

    /// Puts a slot a record's slot of registers gives at `path` in the `Paths` of slots, with the
    /// module of the record's declaration or addition that holds it (0090). It never joins: a
    /// slot of the record of that name, declared or given, of any module, repeats it (D13).
    ///
    /// # Errors
    /// [`Kind::Repeated`] when any module has `path` already.
    pub(crate) fn insert_expanded_slot(
        &mut self,
        path: String,
        slot: Member<'d, Slot>,
    ) -> Result<(), Kind> {
        if self.target_paths.every_path().contains_key(&path) {
            return Err(Kind::Repeated(path));
        }
        let module = slot.module();
        self.target_paths
            .insert::<Slot>(path, slot, module)
            .map(|_| ())
    }

    /// The node of the kind found in the `Paths` of `Target` at the path `at`, to keep an
    /// addition the module being built writes to it. Where there is none, the addition's path is
    /// failed once every module is joined (0092).
    fn find_node_mut<Target: ?Sized + 'd>(
        &mut self,
        at: &Segments<'d>,
    ) -> Option<&mut <TargetPaths<'d> as Lookup<Target>>::Found>
    where
        TargetPaths<'d>: Lookup<Target>,
    {
        let paths = Lookup::<Target>::paths_mut(&mut self.target_paths);
        let id = paths.find(&at.text())?;
        Some(paths.found_mut(id))
    }

    /// Puts a node built at `at` at its path in the `Paths` of its kind, `Target`, which holds it
    /// as a trait object. A path already there fails at the place of the name `at` ends in, when
    /// a list writes it, and otherwise at `declaration`, the place of the node's declaration
    /// (0091).
    fn insert_node_as<Target: ?Sized + 'd, N: Node<'d>>(
        &mut self,
        node: N,
        at: &Segments<'d>,
        declaration: &'d Place,
    ) -> Option<Id<Target>>
    where
        TargetPaths<'d>: Lookup<Target, Found = N>,
    {
        let path = node.path().text().to_owned();
        self.insert::<Target>(path, node, Some(at.place().unwrap_or(declaration)))
    }

    /// Puts a node built at `at` at its path in the `Paths` of its declaration's type, as
    /// `insert_node_as` does, and compares it with an earlier module's declaration there.
    fn insert_node<N: Node<'d>>(&mut self, node: N, at: &Segments<'d>, declaration: &'d Place)
    where
        N::Declaration: Repeats + Sized,
        TargetPaths<'d>: Lookup<N::Declaration, Found = N>,
    {
        let path = node.path().text().to_owned();
        if let Some(id) = self.insert_node_as::<N::Declaration, N>(node, at, declaration) {
            self.compare(id, &path);
        }
    }

    /// Puts a member walked at `at`, `<holder>#<name>`, in the `Paths` of `Target`, which holds it
    /// as a trait object. A path already there fails at the place of the name `at` ends in, or
    /// else of the member.
    fn insert_member_as<Target: Located + ?Sized + 'd>(
        &mut self,
        member: &'d Target,
        at: &Segments<'d>,
    ) -> Option<Id<Target>>
    where
        TargetPaths<'d>: Lookup<Target, Found = Member<'d, Target>>,
    {
        self.insert::<Target>(
            at.text(),
            Member::of(member, NodePath::of(&at.holder()), self.module),
            Some(at.place().unwrap_or(member.place())),
        )
    }

    /// Puts a member walked at `at` in the `Paths` of its type, as `insert_member_as` does, and
    /// compares it with an earlier module's declaration there.
    fn insert_member<Target: Located + Repeats + 'd>(
        &mut self,
        member: &'d Target,
        at: &Segments<'d>,
    ) where
        TargetPaths<'d>: Lookup<Target, Found = Member<'d, Target>>,
    {
        if let Some(id) = self.insert_member_as(member, at) {
            self.compare(id, &at.text());
        }
    }

    /// Joins a layout, or a layout addition, of the module being built to the layout at `at`
    /// (0048, 0092). A later module's letters fill only the `_` bits of the joined pattern, over
    /// the bits both have: a `0` or `1` fails with `PatternConstant` at that bit, and a letter on
    /// a written bit with `Repeated`. Where no layout is, it joins nothing and says so, for the
    /// caller to keep a layout or fail an addition.
    #[must_use]
    fn join_layout<LayoutKind>(
        &mut self,
        pattern: Option<&'d BitPattern>,
        fields: Option<&'d List<LayoutField<LayoutKind>>>,
        place: &'d Place,
        at: &Segments<'d>,
    ) -> bool
    where
        LayoutKind: Declared,
        TargetPaths<'d>:
            Lookup<BitLayoutDeclaration<LayoutKind>, Found = BitLayout<'d, LayoutKind>>,
    {
        let path = at.text();
        let paths = Lookup::<BitLayoutDeclaration<LayoutKind>>::paths_mut(&mut self.target_paths);
        let Some(id) = paths.find(&path) else {
            return false;
        };
        let layout = paths.found(id);
        if layout.writes(self.module) {
            self.failures
                .push(Failure::new(Kind::Repeated(path), Some(place.clone())));
            return true;
        }
        let joined = layout.pattern();
        for (written, bit) in pattern
            .iter()
            .flat_map(|pattern| pattern.bits())
            .zip(joined)
        {
            let kind = match (written, bit) {
                (Bit::Zero(_) | Bit::One(_), _) => Kind::PatternConstant,
                (Bit::Letter(_), Bit::Zero(_) | Bit::One(_) | Bit::Letter(_)) => {
                    Kind::Repeated(path.clone())
                }
                (Bit::Blank(_), _) | (Bit::Letter(_), Bit::Blank(_)) => continue,
            };
            self.failures
                .push(Failure::new(kind, Some(written.place().clone())));
        }
        paths.found_mut(id).join(pattern, fields, self.module);
        true
    }
}

/// An addition is walked where it is read; its path is checked once every module is joined
/// (0092).
impl<'d> Adds<'d> for Assembled<'d> {
    fn add(&mut self, addition: &'d Place, at: &Segments<'d>) {
        self.additions.push((at.text(), addition));
    }
}

/// The items of a map, without its additions.
fn items<Item: Declared>(map: &Map<Item>) -> impl Iterator<Item = (&String, &Item)> {
    map.items()
        .iter()
        .filter_map(|(name, element)| item(element).map(|item| (name.text(), item)))
}

/// A collection's element when it is an item, not an addition.
fn item<Item: Declared>(element: &Element<Item>) -> Option<&Item> {
    match element {
        Element::Item(item) => Some(item),
        Element::Addition(_) => None,
    }
}

/// The references an extension's `depends` writes.
fn dependencies(declaration: &ExtensionDeclaration) -> Vec<&Reference<ExtensionDeclaration>> {
    fn collect<'a>(
        set: &'a Set<Reference<ExtensionDeclaration>>,
        found: &mut Vec<&'a Reference<ExtensionDeclaration>>,
    ) {
        match set {
            Set::Item(reference) => found.push(reference),
            Set::Range(_) => {}
            Set::List(sets, _) => sets.iter().for_each(|set| collect(set, found)),
        }
    }
    let mut found = Vec::new();
    if let ExtensionDeclaration::Literal(literal) = declaration
        && let Some(depends) = literal.depends()
    {
        collect(depends, &mut found);
    }
    found
}

/// The paths of the registers a declaration at `at` gives: its own, or for a template, one for
/// each number of the ranges of its `array` (`R{n}` → `R0` … `R15`, 0043).
fn register_paths<'d>(declaration: &RegisterDeclaration, at: Segments<'d>) -> Vec<Segments<'d>> {
    let mut paths = vec![at];
    let RegisterDeclaration::Literal(literal) = declaration else {
        return paths;
    };
    for (placeholder, range) in literal.array().iter().flat_map(items) {
        let Range::Literal(range) = range else {
            continue;
        };
        let start = *range.start().value();
        let end = range.end().as_ref().map_or(start, |end| *end.value());
        paths = paths
            .iter()
            .flat_map(|path| (start..=end).map(|number| path.filled(placeholder, number)))
            .collect();
    }
    paths
}

/// An optional child is built when it is there.
impl SkipsAbsent for Assembled<'_> {}

impl<'d> Build<'d, ModuleDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d ModuleDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        // A module's root read no YAML and has no place (0091); its path is the first inserted.
        self.insert::<ModuleDeclaration>(
            path.text().to_owned(),
            crate::node::module::Module::of(declaration, path, self.module),
            None,
        );
        declaration.build_children(self, &at);
    }
}

/// A layout is kept at the path it is walked at, the path of what holds it, and a later module's
/// layout there joins it (0048, 0092); its fields are members of that path, `#<field>` or
/// `#<slot>.<field>`.
impl<'d, LayoutKind> Build<'d, BitLayoutDeclaration<LayoutKind>> for Assembled<'d>
where
    LayoutKind: Declared,
    TargetPaths<'d>: Lookup<BitLayoutDeclaration<LayoutKind>, Found = BitLayout<'d, LayoutKind>>,
    List<LayoutField<LayoutKind>>: Members<'d, Self>,
{
    fn build(&mut self, layout: &'d BitLayoutDeclaration<LayoutKind>, at: Segments<'d>) {
        let pattern = layout.pattern();
        let fields = layout.fields();
        if !self.join_layout(Some(pattern), Some(fields), layout.place(), &at) {
            // A layout is no node or member, so its path is not among every path.
            let paths =
                Lookup::<BitLayoutDeclaration<LayoutKind>>::paths_mut(&mut self.target_paths);
            if let Err(kind) = paths.insert(at.text(), BitLayout::of(pattern, fields, self.module))
            {
                self.failures
                    .push(Failure::new(kind, Some(layout.place().clone())));
            }
        }
        fields.build_members(self, &at);
    }
}

/// A layout addition is joined to the layout at the path walked (0048, 0092); its fields are
/// members of that path, as the layout's are. An addition never puts a layout where none is: it
/// fails `NoTarget` at its place.
impl<'d, LayoutKind> Build<'d, BitLayoutAddition<LayoutKind>> for Assembled<'d>
where
    LayoutKind: Declared,
    TargetPaths<'d>: Lookup<BitLayoutDeclaration<LayoutKind>, Found = BitLayout<'d, LayoutKind>>,
    List<LayoutField<LayoutKind>>: Members<'d, Self>,
{
    fn build(&mut self, addition: &'d BitLayoutAddition<LayoutKind>, at: Segments<'d>) {
        if !self.join_layout(
            addition.pattern().as_ref(),
            addition.fields().as_ref(),
            addition.place(),
            &at,
        ) {
            self.failures
                .push(Failure::new(Kind::NoTarget, Some(addition.place().clone())));
            return;
        }
        addition.fields().build_members(self, &at);
    }
}

/// What an extension adds to the frame (a child with a path part of its own) is walked at the
/// frame's path: its new items are members there, and a slot of a name the frame has joins it
/// (0071, 0092). The additions with no path part are walked into by their module.
impl<'d> Build<'d, RecordAddition> for Assembled<'d> {
    fn build(&mut self, addition: &'d RecordAddition, at: Segments<'d>) {
        Build::<RecordDeclaration>::build_addition(self, addition, at);
    }
}

impl<'d> Build<'d, LandingDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d LandingDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            Landing::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

/// A layout field, of a layout's `fields`; its values are its members, `.<value>`.
impl<'d, LayoutKind> Build<'d, LayoutField<LayoutKind>> for Assembled<'d>
where
    LayoutKind: Declared,
    LayoutField<LayoutKind>: Children<'d, Self>,
    LayoutField<LayoutKind>: Repeats,
    TargetPaths<'d>: Lookup<LayoutField<LayoutKind>, Found = Member<'d, LayoutField<LayoutKind>>>,
{
    fn build(&mut self, field: &'d LayoutField<LayoutKind>, at: Segments<'d>) {
        self.insert_member::<LayoutField<LayoutKind>>(field, &at);
        field.build_children(self, &at);
    }
}

impl<'d> Build<'d, EnumeratedValue> for Assembled<'d> {
    fn build(&mut self, value: &'d EnumeratedValue, at: Segments<'d>) {
        self.insert_member::<EnumeratedValue>(value, &at);
        value.build_children(self, &at);
    }
}

/// A field of a table, or of the encodings of a group's registers.
impl<'d, Item> Build<'d, TableField<Item>> for Assembled<'d>
where
    Item: Declared,
    TableField<Item>: Children<'d, Self>,
    TableField<Item>: Repeats,
    TargetPaths<'d>: Lookup<TableField<Item>, Found = Member<'d, TableField<Item>>>,
{
    fn build(&mut self, field: &'d TableField<Item>, at: Segments<'d>) {
        self.insert_member::<TableField<Item>>(field, &at);
        self.insert_member_as::<dyn AnyField>(field, &at);
        field.build_children(self, &at);
    }
}

/// An entry of the table of sizes, taken as a size, a size of any module, a width and an entry.
impl<'d> Build<'d, Size> for Assembled<'d> {
    fn build(&mut self, entry: &'d Size, at: Segments<'d>) {
        self.insert_member::<Size>(entry, &at);
        self.insert_member_as::<dyn AnySize>(entry, &at);
        self.insert_member_as::<dyn Width>(entry, &at);
        self.insert_member_as::<dyn Entry>(entry, &at);
        entry.build_children(self, &at);
    }
}

impl<'d> Build<'d, MemoryOrder> for Assembled<'d> {
    fn build(&mut self, entry: &'d MemoryOrder, at: Segments<'d>) {
        self.insert_member::<MemoryOrder>(entry, &at);
        self.insert_member_as::<dyn Entry>(entry, &at);
        entry.build_children(self, &at);
    }
}

/// No place takes a condition code but as an entry.
impl<'d> Build<'d, ConditionCode> for Assembled<'d> {
    fn build(&mut self, entry: &'d ConditionCode, at: Segments<'d>) {
        self.insert_member_as::<dyn Entry>(entry, &at);
        entry.build_children(self, &at);
    }
}

/// No place takes a floating-point condition but as an entry.
impl<'d> Build<'d, FloatCondition> for Assembled<'d> {
    fn build(&mut self, entry: &'d FloatCondition, at: Segments<'d>) {
        self.insert_member_as::<dyn Entry>(entry, &at);
        entry.build_children(self, &at);
    }
}

/// An entry of FP's table of sizes, taken as its size, a size of any module, a width and an
/// entry.
impl<'d> Build<'d, FpSize> for Assembled<'d> {
    fn build(&mut self, entry: &'d FpSize, at: Segments<'d>) {
        self.insert_member::<FpSize>(entry, &at);
        self.insert_member_as::<dyn AnySize>(entry, &at);
        self.insert_member_as::<dyn Width>(entry, &at);
        self.insert_member_as::<dyn Entry>(entry, &at);
        entry.build_children(self, &at);
    }
}

impl<'d> Build<'d, Space> for Assembled<'d> {
    fn build(&mut self, space: &'d Space, at: Segments<'d>) {
        self.insert_member::<Space>(space, &at);
        space.build_children(self, &at);
    }
}

impl<'d> Build<'d, LinearAddressField> for Assembled<'d> {
    fn build(&mut self, field: &'d LinearAddressField, at: Segments<'d>) {
        self.insert_member::<LinearAddressField>(field, &at);
        field.build_children(self, &at);
    }
}

/// A descriptor is no member of its own; its layout is kept at its path, `#<descriptor>`.
impl<'d> Build<'d, Descriptor> for Assembled<'d> {
    fn build(&mut self, descriptor: &'d Descriptor, at: Segments<'d>) {
        descriptor.build_children(self, &at);
    }
}

/// A slot of the trigger is no member of its own; its layout is kept at its path, `#<slot>`.
impl<'d> Build<'d, TriggerSlot> for Assembled<'d> {
    fn build(&mut self, slot: &'d TriggerSlot, at: Segments<'d>) {
        slot.build_children(self, &at);
    }
}

/// A range of a register template's `array`, at `#<placeholder>` of each register it gives.
impl<'d> Build<'d, Range<Integer>> for Assembled<'d> {
    fn build(&mut self, range: &'d Range<Integer>, at: Segments<'d>) {
        self.insert_member::<Range<Integer>>(range, &at);
        range.build_children(self, &at);
    }
}

impl<'d> Build<'d, EaField> for Assembled<'d> {
    fn build(&mut self, field: &'d EaField, at: Segments<'d>) {
        self.insert_member::<EaField>(field, &at);
        field.build_children(self, &at);
    }
}

/// An operand, taken as an operand and as a width.
impl<'d> Build<'d, Operand> for Assembled<'d> {
    fn build(&mut self, operand: &'d Operand, at: Segments<'d>) {
        self.insert_member::<Operand>(operand, &at);
        self.insert_member_as::<dyn Width>(operand, &at);
        operand.build_children(self, &at);
    }
}

/// A slot of a record, walked at the record's path, names itself: a described slot and a layout
/// slot are members at `#<name>`, and a layout slot's layout is kept there. A slot of registers is
/// named by each register; the record's node expands it once its set is resolved (0090).
impl<'d> Build<'d, Slot> for Assembled<'d> {
    fn build(&mut self, slot: &'d Slot, at: Segments<'d>) {
        match slot {
            Slot::Literal(SlotLiteral::Described(described)) => {
                if let DescribedSlot::Literal(literal) = described {
                    let name = literal.name();
                    self.insert_member::<Slot>(slot, &at.member(name.text(), name.place()));
                }
                self.build(described, at);
            }
            Slot::Literal(SlotLiteral::Layout(layout)) => {
                let name = layout.name();
                let at = at.member(name.text(), name.place());
                self.insert_member::<Slot>(slot, &at);
                layout.build_children(self, &at);
            }
            Slot::Literal(SlotLiteral::Registers(_)) | Slot::Reference(_) => {
                slot.build_children(self, &at);
            }
        }
    }
}

/// A described slot, of a record's or a frame type's slots, walked at their holder's path, names
/// itself: it is a member at `#<name>`.
impl<'d> Build<'d, DescribedSlot> for Assembled<'d> {
    fn build(&mut self, slot: &'d DescribedSlot, at: Segments<'d>) {
        let at = match slot {
            DescribedSlot::Literal(literal) => {
                let name = literal.name();
                let at = at.member(name.text(), name.place());
                self.insert_member::<DescribedSlot>(slot, &at);
                at
            }
            DescribedSlot::Reference(_) => at,
        };
        slot.build_children(self, &at);
    }
}

/// FP names its flags register by what it does, as the base does.
impl<'d> Build<'d, FpRoleDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d FpRoleDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node_as::<dyn AnyRole, _>(
            Role::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

/// A table of any item type. It keeps each addition a later module writes to it, whose entries
/// are the table's and whose names are seen from that module (0071, 0090).
impl<'d, Item> Build<'d, TableDeclaration<Item>> for Assembled<'d>
where
    Item: Declared,
    TableDeclaration<Item>: Children<'d, Self> + AnyTableCodes<'d>,
    <TableDeclaration<Item> as Augmentable>::Addition:
        Children<'d, Self> + Located + TableCodes<'d>,
{
    fn build(&mut self, declaration: &'d TableDeclaration<Item>, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node_as::<dyn AnyTable, _>(
            Table::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }

    fn build_addition(
        &mut self,
        addition: &'d <TableDeclaration<Item> as Augmentable>::Addition,
        at: Segments<'d>,
    ) {
        let module = self.module;
        if let Some(table) = self.find_node_mut::<dyn AnyTable>(&at) {
            table.join(addition, module);
        }
        self.add(addition.place(), &at);
        addition.build_children(self, &at);
    }
}

/// What an extension adds to a table (a child with a path part of its own) is walked at the
/// table's path, as an addition to it (0071, 0092).
impl<'d, Item> Build<'d, TableAddition<Item>> for Assembled<'d>
where
    Item: Declared,
    Self: Build<'d, TableDeclaration<Item>>,
    TableAddition<Item>: Children<'d, Self>,
{
    fn build(&mut self, addition: &'d TableAddition<Item>, at: Segments<'d>) {
        Build::<TableDeclaration<Item>>::build_addition(self, addition, at);
    }
}

impl<'d> Build<'d, OpcodeSpaceDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d OpcodeSpaceDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            OpcodeSpace::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

/// The page table keeps each addition a later module writes to it, whose names are seen from that
/// module (0071, 0090).
impl<'d> Build<'d, PageTableDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d PageTableDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            PageTable::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }

    fn build_addition(&mut self, addition: &'d PageTableAddition, at: Segments<'d>) {
        let module = self.module;
        if let Some(page_table) = self.find_node_mut::<PageTableDeclaration>(&at) {
            page_table.join(addition, module);
        }
        self.add(addition.place(), &at);
        addition.build_children(self, &at);
    }
}

/// What an extension adds to the page table (a child with a path part of its own) is walked at
/// the page table's path, as an addition to it (0071, 0092).
impl<'d> Build<'d, PageTableAddition> for Assembled<'d> {
    fn build(&mut self, addition: &'d PageTableAddition, at: Segments<'d>) {
        Build::<PageTableDeclaration>::build_addition(self, addition, at);
    }
}

impl<'d> Build<'d, TriggerDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d TriggerDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            Trigger::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

/// The role of any module: the base's or FP's.
impl<'d> Build<'d, RoleDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d RoleDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node_as::<dyn AnyRole, _>(
            Role::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

/// A group keeps each addition a later module writes to it, so a template that addition lists
/// finds its name with placeholders there (0090).
impl<'d> Build<'d, GroupDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d GroupDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            Group::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }

    fn build_addition(&mut self, addition: &'d GroupAddition, at: Segments<'d>) {
        let module = self.module;
        if let Some(group) = self.find_node_mut::<GroupDeclaration>(&at) {
            group.join(addition, module);
        }
        self.add(addition.place(), &at);
        addition.build_children(self, &at);
    }
}

/// The list of control registers is the node at its directory; its registers are its children
/// (0043).
impl<'d> Build<'d, ControlRegistersDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d ControlRegistersDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            ControlRegisters::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

/// A template gives a register for each number of its ranges; each is walked at its own path, so
/// its members, the ranges among them, are at `<register>#<name>`.
impl<'d> Build<'d, RegisterDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d RegisterDeclaration, at: Segments<'d>) {
        for (index, at) in register_paths(declaration, at).into_iter().enumerate() {
            let register = Register::of(
                declaration,
                NodePath::of(&at),
                NodePath::of(&at.parent()),
                at.last().unwrap_or_default().to_owned(),
                index == 0,
                self.module,
            );
            self.insert_node(register, &at, declaration.place());
            declaration.build_children(self, &at);
        }
    }
}

impl<'d> Build<'d, CpuidClassDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d CpuidClassDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            CpuidClass::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

impl<'d> Build<'d, LeafDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d LeafDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            Leaf::of(declaration, path, NodePath::of(&at.parent()), self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

impl<'d> Build<'d, IndexDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d IndexDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            Index::of(declaration, path, NodePath::of(&at.parent()), self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

impl<'d> Build<'d, FormatDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d FormatDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            Format::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

/// An EA profile of any module.
impl<'d, Kind> Build<'d, ProfileDeclaration<Kind>> for Assembled<'d>
where
    Kind: Declared,
    ProfileDeclaration<Kind>: Children<'d, Self>,
{
    fn build(&mut self, declaration: &'d ProfileDeclaration<Kind>, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node_as::<dyn AnyProfile, _>(
            Profile::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

/// An EA form of any module. It keeps each addition a later module writes to it, whose names are
/// seen from that module (0071, 0090).
impl<'d, Kind> Build<'d, FormDeclaration<Kind>> for Assembled<'d>
where
    Kind: Declared,
    FormDeclaration<Kind>: Children<'d, Self> + AnyFormNames<'d>,
    <FormDeclaration<Kind> as Augmentable>::Addition: Children<'d, Self> + Located + FormNames<'d>,
{
    fn build(&mut self, declaration: &'d FormDeclaration<Kind>, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node_as::<dyn AnyForm, _>(
            Form::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }

    fn build_addition(
        &mut self,
        addition: &'d <FormDeclaration<Kind> as Augmentable>::Addition,
        at: Segments<'d>,
    ) {
        let module = self.module;
        if let Some(form) = self.find_node_mut::<dyn AnyForm>(&at) {
            form.join(addition, module);
        }
        self.add(addition.place(), &at);
        addition.build_children(self, &at);
    }
}

impl<'d> Build<'d, EventClassDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d EventClassDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            EventClass::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

impl<'d> Build<'d, EventDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d EventDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            Event::of(declaration, path, NodePath::of(&at.parent()), self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

impl<'d> Build<'d, ErrorCodeDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d ErrorCodeDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            ErrorCode::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

impl<'d> Build<'d, FrameTypeDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d FrameTypeDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            FrameType::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }
}

/// A record keeps each addition a later module writes to it, whose slots are the record's and
/// whose names are seen from that module (0090).
impl<'d> Build<'d, RecordDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d RecordDeclaration, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node(
            Record::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }

    fn build_addition(&mut self, addition: &'d RecordAddition, at: Segments<'d>) {
        let module = self.module;
        if let Some(record) = self.find_node_mut::<RecordDeclaration>(&at) {
            record.join(addition, module);
        }
        self.add(addition.place(), &at);
        addition.build_children(self, &at);
    }
}

/// An instruction of any module. It keeps each addition a later module writes to it, whose
/// operands, forms and aliases are the instruction's and whose names are seen from that module
/// (0090).
impl<'d, Payload, Keys> Build<'d, InstructionDeclaration<Payload, Keys>> for Assembled<'d>
where
    Payload: Declared,
    Keys: Declared,
    InstructionDeclaration<Payload, Keys>: Children<'d, Self> + AnyInstructionNames<'d>,
    <InstructionDeclaration<Payload, Keys> as Augmentable>::Addition:
        Children<'d, Self> + Located + InstructionNames<'d>,
{
    fn build(&mut self, declaration: &'d InstructionDeclaration<Payload, Keys>, at: Segments<'d>) {
        let path = NodePath::of(&at);
        self.insert_node_as::<dyn AnyInstruction, _>(
            Instruction::of(declaration, path, self.module),
            &at,
            declaration.place(),
        );
        declaration.build_children(self, &at);
    }

    fn build_addition(
        &mut self,
        addition: &'d <InstructionDeclaration<Payload, Keys> as Augmentable>::Addition,
        at: Segments<'d>,
    ) {
        let module = self.module;
        if let Some(instruction) = self.find_node_mut::<dyn AnyInstruction>(&at) {
            instruction.join(addition, module);
        }
        self.add(addition.place(), &at);
        addition.build_children(self, &at);
    }
}

/// An item of the list of extensions waits to be paired with its addition (0043).
impl<'d> Build<'d, ExtensionDeclaration> for Assembled<'d> {
    fn build(&mut self, declaration: &'d ExtensionDeclaration, at: Segments<'d>) {
        self.listed.push((declaration, at));
    }
}
