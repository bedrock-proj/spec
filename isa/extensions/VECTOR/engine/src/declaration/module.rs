use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_isa::declaration::cpuid::class::leaf::index::Index;
use bedrock_isa::declaration::ea::profile::Profile;
use bedrock_isa::declaration::event::class::Class as EventClass;
use bedrock_isa::declaration::instruction::Instruction;
use bedrock_isa::declaration::record::Record;
use bedrock_isa::declaration::register::group::Group;

#[declaration]
pub struct Module {
    #[child(directory = "cpuid", list = "index.yaml")]
    cpuid: DirectoryCollection<Index>,
    #[child(directory = "ea", list = "profile.yaml")]
    ea: DirectoryCollection<Profile>,
    #[child(directory = "event", list = "class.yaml")]
    event_classes: DirectoryCollection<EventClass>,
    #[child(directory = "instructions", list = "instruction.yaml")]
    instructions: DirectoryCollection<Instruction>,
    #[child(directory = "registers", list = "register.yaml")]
    registers: DirectoryCollection<Group>,
    #[child(directory = "state_records", list = "state_record.yaml")]
    state_records: DirectoryCollection<Record>,
}
