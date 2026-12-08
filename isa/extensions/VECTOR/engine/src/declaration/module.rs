use bedrock_declaration::augment::augmentable::Augmentable;
use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_isa::declaration::cpuid::classes::Classes as CpuidClasses;
use bedrock_isa::declaration::ea::profile::Profile;
use bedrock_isa::declaration::event::classes::Classes as EventClasses;
use bedrock_isa::declaration::instruction::Instruction;
use bedrock_isa::declaration::record::Record;
use bedrock_isa::declaration::register::group::Group;

#[declaration(root)]
pub struct Module {
    #[child(directory = "cpuid", file = "class.yaml")]
    cpuid: <CpuidClasses as Augmentable>::Addition,
    #[child(directory = "ea", list = "profile.yaml", item = "profile.yaml")]
    ea: DirectoryCollection<Profile>,
    #[child(directory = "event", file = "class.yaml")]
    event_classes: <EventClasses as Augmentable>::Addition,
    #[child(
        directory = "instructions",
        list = "instruction.yaml",
        item = "instruction.yaml"
    )]
    instructions: DirectoryCollection<Instruction>,
    #[child(directory = "registers", list = "register.yaml", item = "group.yaml")]
    registers: DirectoryCollection<Group>,
    #[child(
        directory = "state_records",
        list = "state_record.yaml",
        item = "record.yaml"
    )]
    state_records: DirectoryCollection<Record>,
}
