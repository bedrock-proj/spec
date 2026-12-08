use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::table::Table;

use crate::declaration::condition_code::ConditionCode;
use crate::declaration::control_registers::ControlRegisters;
use crate::declaration::cpuid::classes::Classes as CpuidClasses;
use crate::declaration::data_format::Format;
use crate::declaration::ea::profile::Profile;
use crate::declaration::event::classes::Classes as EventClasses;
use crate::declaration::event::error_code::ErrorCode;
use crate::declaration::event::frame_types::FrameTypes;
use crate::declaration::extension::Extension;
use crate::declaration::instruction::Instruction;
use crate::declaration::memory::memory_order::MemoryOrder;
use crate::declaration::memory::page_table::PageTable;
use crate::declaration::opcode_space::OpcodeSpace;
use crate::declaration::record::Record;
use crate::declaration::register::group::Group;
use crate::declaration::register::role::Role;
use crate::declaration::size::Size;
use crate::declaration::trigger::Trigger;

#[declaration(root)]
pub struct Module {
    #[child(directory = ".", file = "condition_code.yaml", part = "condition_code")]
    condition_code: Table<ConditionCode>,
    #[child(directory = "control_registers", file = "control_register.yaml", node)]
    control_registers: ControlRegisters,
    #[child(directory = "cpuid", file = "class.yaml")]
    cpuid: CpuidClasses,
    #[child(directory = "ea", list = "profile.yaml", item = "profile.yaml")]
    ea: DirectoryCollection<Profile>,
    #[child(
        directory = "event/error_codes",
        list = "error_code.yaml",
        item = "error_code.yaml"
    )]
    error_codes: DirectoryCollection<ErrorCode>,
    #[child(directory = "event", file = "class.yaml")]
    event_classes: EventClasses,
    #[child(
        directory = "extensions",
        list = "extension.yaml",
        item = "extension.yaml"
    )]
    extensions: DirectoryCollection<Extension>,
    #[child(directory = "event", file = "record.yaml", part = "frame")]
    frame: Record,
    #[child(directory = "event/frame_types", file = "frame_type.yaml")]
    frame_types: FrameTypes,
    #[child(
        directory = "instructions",
        list = "instruction.yaml",
        item = "instruction.yaml"
    )]
    instructions: DirectoryCollection<Instruction>,
    #[child(
        directory = "memory",
        file = "memory_order.yaml",
        part = "memory_order"
    )]
    memory_order: Table<MemoryOrder>,
    #[child(directory = ".", file = "opcode_space.yaml", part = "opcode_space")]
    opcode_space: OpcodeSpace,
    #[child(directory = "memory", file = "page_table.yaml", part = "page_table")]
    page_table: PageTable,
    #[child(directory = "data_formats", list = "format.yaml", item = "format.yaml")]
    data_formats: DirectoryCollection<Format>,
    #[child(directory = "registers", file = "role.yaml", part = "role")]
    register_role: Role,
    #[child(directory = "registers", list = "register.yaml", item = "group.yaml")]
    registers: DirectoryCollection<Group>,
    #[child(directory = ".", file = "size.yaml", part = "size")]
    size: Table<Size>,
    #[child(
        directory = "stack_records",
        list = "stack_record.yaml",
        item = "record.yaml"
    )]
    stack_records: DirectoryCollection<Record>,
    #[child(
        directory = "state_records",
        list = "state_record.yaml",
        item = "record.yaml"
    )]
    state_records: DirectoryCollection<Record>,
    #[child(directory = ".", file = "trigger.yaml", part = "trigger")]
    trigger: Trigger,
}
