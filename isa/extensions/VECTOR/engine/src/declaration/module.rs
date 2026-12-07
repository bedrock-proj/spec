use bedrock_declaration::augment::augmentable::Augmentable;
use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_isa::declaration::cpuid::class::leaf::indices::Indices;
use bedrock_isa::declaration::ea::profile::Profile;
use bedrock_isa::declaration::event::classes::Classes as EventClasses;
use bedrock_isa::declaration::instruction::Instruction;
use bedrock_isa::declaration::record::Record;
use bedrock_isa::declaration::register::group::Group;

#[declaration]
pub struct Module {
    #[child(directory = "cpuid", part = "index")]
    cpuid: <Indices as Augmentable>::Addition,
    #[child(directory = "ea", list = "profile.yaml")]
    ea: DirectoryCollection<Profile>,
    #[child(directory = "event", part = "class")]
    event_classes: <EventClasses as Augmentable>::Addition,
    #[child(directory = "instructions", list = "instruction.yaml")]
    instructions: DirectoryCollection<Instruction>,
    #[child(directory = "registers", list = "register.yaml")]
    registers: DirectoryCollection<Group>,
    #[child(directory = "state_records", list = "state_record.yaml")]
    state_records: DirectoryCollection<Record>,
}
