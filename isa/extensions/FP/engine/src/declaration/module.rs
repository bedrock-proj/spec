use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::table::Table;
use bedrock_isa::declaration::cpuid::class::leaf::index::Index;
use bedrock_isa::declaration::event::class::Class as EventClass;
use bedrock_isa::declaration::record::Record;
use bedrock_isa::declaration::register::format::Format;
use bedrock_isa::declaration::register::group::Group;

use crate::declaration::ea::profile::Profile;
use crate::declaration::float_condition::FloatCondition;
use crate::declaration::instruction::Instruction;
use crate::declaration::register::role::Role;
use crate::declaration::size::Size;

#[declaration]
pub struct Module {
    #[child(directory = "cpuid", list = "index.yaml")]
    cpuid: DirectoryCollection<Index>,
    #[child(directory = "ea", list = "profile.yaml")]
    ea: DirectoryCollection<Profile>,
    #[child(directory = "event", list = "class.yaml")]
    event_classes: DirectoryCollection<EventClass>,
    #[child(directory = ".", part = "float_condition")]
    float_condition: Table<FloatCondition>,
    #[child(directory = "instructions", list = "instruction.yaml")]
    instructions: DirectoryCollection<Instruction>,
    #[child(directory = "registers/formats", list = "format.yaml")]
    register_formats: DirectoryCollection<Format>,
    #[child(directory = "registers", part = "role")]
    register_role: Role,
    #[child(directory = "registers", list = "register.yaml")]
    registers: DirectoryCollection<Group>,
    #[child(directory = ".", part = "size")]
    size: Table<Size>,
    #[child(directory = "state_records", list = "state_record.yaml")]
    state_records: DirectoryCollection<Record>,
}
