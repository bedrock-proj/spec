use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::table::Table;

use crate::declaration::condition_code::ConditionCode;
use crate::declaration::control_registers::ControlRegisters;
use crate::declaration::cpuid::class::Class;
use crate::declaration::data_format::Format;
use crate::declaration::ea::profile::Profile;
use crate::declaration::event::class::Class as EventClass;
use crate::declaration::event::error_code::ErrorCode;
use crate::declaration::event::frame_type::FrameType;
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

#[declaration]
pub struct Module {
    #[child(directory = ".", part = "condition_code")]
    condition_code: Table<ConditionCode>,
    #[child(directory = "control_registers", part = "control_register")]
    control_registers: ControlRegisters,
    #[child(directory = "cpuid", list = "class.yaml")]
    cpuid: DirectoryCollection<Class>,
    #[child(directory = "ea", list = "profile.yaml")]
    ea: DirectoryCollection<Profile>,
    #[child(directory = "event/error_codes", list = "error_code.yaml")]
    error_codes: DirectoryCollection<ErrorCode>,
    #[child(directory = "event", list = "class.yaml")]
    event_classes: DirectoryCollection<EventClass>,
    #[child(directory = "extensions", list = "extension.yaml")]
    extensions: DirectoryCollection<Extension>,
    #[child(directory = "event", part = "record")]
    frame: Record,
    #[child(directory = "event/frame_types", list = "frame_type.yaml")]
    frame_types: DirectoryCollection<FrameType>,
    #[child(directory = "instructions", list = "instruction.yaml")]
    instructions: DirectoryCollection<Instruction>,
    #[child(directory = "memory", part = "memory_order")]
    memory_order: Table<MemoryOrder>,
    #[child(directory = ".", part = "opcode_space")]
    opcode_space: OpcodeSpace,
    #[child(directory = "memory", part = "page_table")]
    page_table: PageTable,
    #[child(directory = "data_formats", list = "format.yaml")]
    data_formats: DirectoryCollection<Format>,
    #[child(directory = "registers", part = "role")]
    register_role: Role,
    #[child(directory = "registers", list = "register.yaml")]
    registers: DirectoryCollection<Group>,
    #[child(directory = ".", part = "size")]
    size: Table<Size>,
    #[child(directory = "stack_records", list = "stack_record.yaml")]
    stack_records: DirectoryCollection<Record>,
    #[child(directory = "state_records", list = "state_record.yaml")]
    state_records: DirectoryCollection<Record>,
    #[child(directory = ".", part = "trigger")]
    trigger: Trigger,
}
