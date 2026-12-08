use bedrock_declaration::augment::augmentable::Augmentable;
use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::table::Table;
use bedrock_isa::declaration::cpuid::classes::Classes as CpuidClasses;
use bedrock_isa::declaration::data_format::Format;
use bedrock_isa::declaration::event::classes::Classes as EventClasses;
use bedrock_isa::declaration::record::Record;
use bedrock_isa::declaration::register::group::Group;

use crate::declaration::ea::profile::Profile;
use crate::declaration::float_condition::FloatCondition;
use crate::declaration::instruction::Instruction;
use crate::declaration::register::role::Role;
use crate::declaration::size::Size;

#[declaration(root)]
pub struct Module {
    #[child(directory = "cpuid", file = "class.yaml")]
    cpuid: <CpuidClasses as Augmentable>::Addition,
    #[child(directory = "ea", list = "profile.yaml", item = "profile.yaml")]
    ea: DirectoryCollection<Profile>,
    #[child(directory = "event", file = "class.yaml")]
    event_classes: <EventClasses as Augmentable>::Addition,
    #[child(
        directory = ".",
        file = "float_condition.yaml",
        part = "float_condition"
    )]
    float_condition: Table<FloatCondition>,
    #[child(
        directory = "instructions",
        list = "instruction.yaml",
        item = "instruction.yaml"
    )]
    instructions: DirectoryCollection<Instruction>,
    #[child(directory = "data_formats", list = "format.yaml", item = "format.yaml")]
    data_formats: DirectoryCollection<Format>,
    #[child(directory = "registers", file = "role.yaml", part = "role")]
    register_role: Role,
    #[child(directory = "registers", list = "register.yaml", item = "group.yaml")]
    registers: DirectoryCollection<Group>,
    #[child(directory = ".", file = "size.yaml", part = "size")]
    size: Table<Size>,
    #[child(
        directory = "state_records",
        list = "state_record.yaml",
        item = "record.yaml"
    )]
    state_records: DirectoryCollection<Record>,
}
