use std::collections::HashMap;

use bedrock_cfi::declaration::landing::Landing as LandingDeclaration;
use bedrock_declaration::layout::bit_layout::BitLayout as BitLayoutDeclaration;
use bedrock_declaration::layout::enumerated_value::EnumeratedValue;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::reference::id::Id;
use bedrock_declaration::set::range::Range;
use bedrock_declaration::table::any_field::AnyField;
use bedrock_declaration::table::any_table::AnyTable;
use bedrock_declaration::table::entry::Entry;
use bedrock_declaration::table::field::Field as TableField;
use bedrock_declaration::value::integer::Integer;
use bedrock_fp::declaration::float_condition::FloatCondition;
use bedrock_fp::declaration::size::Size as FpSize;
use bedrock_isa::declaration::condition_code::ConditionCode;
use bedrock_isa::declaration::control_registers::ControlRegisters as ControlRegistersDeclaration;
use bedrock_isa::declaration::cpuid::class::Class as CpuidClassDeclaration;
use bedrock_isa::declaration::cpuid::class::leaf::Leaf as LeafDeclaration;
use bedrock_isa::declaration::cpuid::class::leaf::index::Index as IndexDeclaration;
use bedrock_isa::declaration::cpuid::class::leaf::index::Kind as IndexKind;
use bedrock_isa::declaration::data_format::Format as FormatDeclaration;
use bedrock_isa::declaration::ea::profile::any_profile::AnyProfile;
use bedrock_isa::declaration::ea::profile::form::any_form::AnyForm;
use bedrock_isa::declaration::ea::profile::form::field::Field as EaField;
use bedrock_isa::declaration::event::class::Class as EventClassDeclaration;
use bedrock_isa::declaration::event::class::event::Event as EventDeclaration;
use bedrock_isa::declaration::event::error_code::ErrorCode as ErrorCodeDeclaration;
use bedrock_isa::declaration::event::frame_type::FrameType as FrameTypeDeclaration;
use bedrock_isa::declaration::extension::Extension as ExtensionDeclaration;
use bedrock_isa::declaration::instruction::any_instruction::AnyInstruction;
use bedrock_isa::declaration::instruction::operand::Operand;
use bedrock_isa::declaration::instruction::operand::width::Width;
use bedrock_isa::declaration::memory::memory_order::MemoryOrder;
use bedrock_isa::declaration::memory::page_table::PageTable as PageTableDeclaration;
use bedrock_isa::declaration::memory::page_table::descriptor::Kind as DescriptorKind;
use bedrock_isa::declaration::memory::page_table::linear_address::field::Field as LinearAddressField;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;
use bedrock_isa::declaration::opcode_space::OpcodeSpace as OpcodeSpaceDeclaration;
use bedrock_isa::declaration::opcode_space::space::Space;
use bedrock_isa::declaration::record::Record as RecordDeclaration;
use bedrock_isa::declaration::record::Slot;
use bedrock_isa::declaration::record::described_slot::DescribedSlot;
use bedrock_isa::declaration::record::layout_slot::Kind as SlotKind;
use bedrock_isa::declaration::register::Register as RegisterDeclaration;
use bedrock_isa::declaration::register::group::Group as GroupDeclaration;
use bedrock_isa::declaration::register::role::any_role::AnyRole;
use bedrock_isa::declaration::size::Size;
use bedrock_isa::declaration::size::any_size::AnySize;
use bedrock_isa::declaration::trigger::Trigger as TriggerDeclaration;
use derive_getters::Getters;

use crate::failure::kind::Kind;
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
use crate::node::module::Module;
use crate::node::opcode_space::OpcodeSpace;
use crate::node::record::Record;
use crate::node::register::Register;
use crate::node::register::group::Group;
use crate::node::register::role::Role;
use crate::node::table::Table;
use crate::node::trigger::Trigger;
use crate::tree::lookup::Lookup;
use crate::tree::paths::Paths;

/// Declares the `Paths` of each target type, a field each, with its `Lookup`: the `Paths` of a
/// type is written once, as one line of `target_paths!`.
macro_rules! target_paths {
    ($($field:ident: $target:ty => $found:ty,)*) => {
        /// The `Paths` of each target type a reference can have: a node kind, a member's type or a
        /// trait (0049, 0089). A node kind's `Paths` holds its nodes; a member's, the member and its
        /// holder. Each is read through `Lookup`. The joined layouts are kept here too, each at the
        /// path of what holds it, for a later module's layout to join (0048); no reference points
        /// at one.
        #[derive(Default, Getters)]
        pub struct TargetPaths<'d> {
            $(
                #[getter(skip)]
                $field: Paths<$target, $found>,
            )*
            /// The path of every node and member, of any type, with the module that declares it first.
            every_path: HashMap<String, crate::module::Module>,
        }

        $(
            impl<'d> Lookup<$target> for TargetPaths<'d> {
                type Found = $found;

                fn paths(&self) -> &Paths<$target, Self::Found> {
                    &self.$field
                }

                fn paths_mut(&mut self) -> &mut Paths<$target, Self::Found> {
                    &mut self.$field
                }
            }
        )*
    };
}

target_paths! {
    modules: ModuleDeclaration => Module<'d>,
    tables: dyn AnyTable => Table<'d>,
    opcode_spaces: OpcodeSpaceDeclaration => OpcodeSpace<'d>,
    page_tables: PageTableDeclaration => PageTable<'d>,
    triggers: TriggerDeclaration => Trigger<'d>,
    roles: dyn AnyRole => Role<'d>,
    groups: GroupDeclaration => Group<'d>,
    control_registers: ControlRegistersDeclaration => ControlRegisters<'d>,
    registers: RegisterDeclaration => Register<'d>,
    cpuid_classes: CpuidClassDeclaration => CpuidClass<'d>,
    leaves: LeafDeclaration => Leaf<'d>,
    indices: IndexDeclaration => Index<'d>,
    data_formats: FormatDeclaration => Format<'d>,
    profiles: dyn AnyProfile => Profile<'d>,
    forms: dyn AnyForm => Form<'d>,
    event_classes: EventClassDeclaration => EventClass<'d>,
    events: EventDeclaration => Event<'d>,
    error_codes: ErrorCodeDeclaration => ErrorCode<'d>,
    frame_types: FrameTypeDeclaration => FrameType<'d>,
    records: RecordDeclaration => Record<'d>,
    instructions: dyn AnyInstruction => Instruction<'d>,
    extensions: ExtensionDeclaration => Extension<'d>,
    landings: LandingDeclaration => Landing<'d>,
    sizes: Size => Member<'d, Size>,
    fp_sizes: FpSize => Member<'d, FpSize>,
    any_sizes: dyn AnySize => Member<'d, dyn AnySize>,
    memory_orders: MemoryOrder => Member<'d, MemoryOrder>,
    entries: dyn Entry => Member<'d, dyn Entry>,
    widths: dyn Width => Member<'d, dyn Width>,
    size_fields: TableField<Size> => Member<'d, TableField<Size>>,
    memory_order_fields: TableField<MemoryOrder> => Member<'d, TableField<MemoryOrder>>,
    float_condition_fields: TableField<FloatCondition> => Member<'d, TableField<FloatCondition>>,
    fp_size_fields: TableField<FpSize> => Member<'d, TableField<FpSize>>,
    condition_code_fields: TableField<ConditionCode> => Member<'d, TableField<ConditionCode>>,
    register_fields: TableField<RegisterDeclaration> => Member<'d, TableField<RegisterDeclaration>>,
    any_fields: dyn AnyField => Member<'d, dyn AnyField>,
    layout_fields: LayoutField => Member<'d, LayoutField>,
    slot_layout_fields: LayoutField<SlotKind> => Member<'d, LayoutField<SlotKind>>,
    index_layout_fields: LayoutField<IndexKind> => Member<'d, LayoutField<IndexKind>>,
    descriptor_layout_fields: LayoutField<DescriptorKind> => Member<'d, LayoutField<DescriptorKind>>,
    enumerated_values: EnumeratedValue => Member<'d, EnumeratedValue>,
    spaces: Space => Member<'d, Space>,
    slots: Slot => Member<'d, Slot>,
    described_slots: DescribedSlot => Member<'d, DescribedSlot>,
    ea_form_fields: EaField => Member<'d, EaField>,
    operands: Operand => Member<'d, Operand>,
    linear_address_fields: LinearAddressField => Member<'d, LinearAddressField>,
    ranges: Range<Integer> => Member<'d, Range<Integer>>,
    layouts: BitLayoutDeclaration => BitLayout<'d>,
    slot_layouts: BitLayoutDeclaration<SlotKind> => BitLayout<'d, SlotKind>,
    index_layouts: BitLayoutDeclaration<IndexKind> => BitLayout<'d, IndexKind>,
    descriptor_layouts: BitLayoutDeclaration<DescriptorKind> => BitLayout<'d, DescriptorKind>,
}

impl<'d> TargetPaths<'d> {
    /// Adds `found`, from `module`, at `path` to the `Paths` of `Target`, and the path to every
    /// path with the module that declares it first. Where an earlier module's declaration is at
    /// `path`, they are one declaration: the node or member there keeps `found`'s too (0092).
    ///
    /// # Errors
    /// [`Kind::Repeated`] when `module` has `path` in the `Paths` of `Target` already.
    pub fn insert<Target: ?Sized + 'd>(
        &mut self,
        path: String,
        found: <Self as Lookup<Target>>::Found,
        module: crate::module::Module,
    ) -> Result<Id<Target>, Kind>
    where
        Self: Lookup<Target>,
        <Self as Lookup<Target>>::Found: Keeps<'d>,
    {
        let paths = <Self as Lookup<Target>>::paths_mut(self);
        if let Some(id) = paths.find(&path) {
            let earlier = paths.found_mut(id).declarations_mut();
            if earlier.kept().iter().any(|&(_, kept)| kept == module) {
                return Err(Kind::Repeated(path));
            }
            earlier.join(found.declarations());
            return Ok(id);
        }
        let id = paths.insert(path.clone(), found)?;
        self.every_path.entry(path).or_insert(module);
        Ok(id)
    }
}
