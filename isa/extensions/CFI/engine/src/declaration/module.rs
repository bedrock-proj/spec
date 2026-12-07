use bedrock_declaration::augment::augmentable::Augmentable;
use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_isa::declaration::control_registers::ControlRegisters;
use bedrock_isa::declaration::event::classes::Classes as EventClasses;
use bedrock_isa::declaration::instruction::Instruction;
use bedrock_isa::declaration::record::Record;
use bedrock_isa::declaration::register::group::Group;

use crate::declaration::landing::Landing;

#[declaration]
pub struct Module {
    #[child(directory = "control_registers", part = "control_register")]
    control_registers: <ControlRegisters as Augmentable>::Addition,
    #[child(directory = "event", part = "class")]
    event_classes: <EventClasses as Augmentable>::Addition,
    #[child(directory = "event", part = "record")]
    frame: <Record as Augmentable>::Addition,
    #[child(directory = "instructions", list = "instruction.yaml")]
    instructions: DirectoryCollection<Instruction>,
    #[child(directory = ".", part = "landing")]
    landing: Landing,
    #[child(directory = "registers", list = "register.yaml")]
    registers: DirectoryCollection<Group>,
    #[child(directory = "stack_records", list = "stack_record.yaml")]
    stack_records: DirectoryCollection<Record>,
    #[child(directory = "state_records", list = "state_record.yaml")]
    state_records: DirectoryCollection<Record>,
}
