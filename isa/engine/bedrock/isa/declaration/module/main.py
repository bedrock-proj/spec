"""`isa/`: the base module."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.condition_code import ConditionCodeDeclaration
from bedrock.isa.declaration.control_register_collection import ControlRegisterCollectionDeclaration
from bedrock.isa.declaration.cpuid.class_collection import CpuidClassCollectionDeclaration
from bedrock.isa.declaration.ea.profile_collection import EaProfileCollectionDeclaration
from bedrock.isa.declaration.event.directory import ProcessorEventDirectoryDeclaration
from bedrock.isa.declaration.extension_collection import ExtensionCollectionDeclaration
from bedrock.isa.declaration.instruction.collection import InstructionCollectionDeclaration
from bedrock.isa.declaration.memory_order import MemoryOrderDeclaration
from bedrock.isa.declaration.opcode_space.main import OpcodeSpaceDeclaration
from bedrock.isa.declaration.page_table.main import PageTableDeclaration
from bedrock.isa.declaration.register.directory import RegisterDirectoryDeclaration
from bedrock.isa.declaration.size.main import SizeDeclaration
from bedrock.isa.declaration.stack_record.collection import StackRecordCollectionDeclaration
from bedrock.isa.declaration.state_record.collection import StateRecordCollectionDeclaration
from bedrock.isa.declaration.trigger_slot import TriggerSlotDeclaration


class ModuleDeclaration(DirectoryDeclaration):
    """The base module: every file under `isa/` outside the extensions' own directories."""

    FILE = None

    condition_code: Annotated[ConditionCodeDeclaration, Child(".")]
    memory_order: Annotated[MemoryOrderDeclaration, Child(".")]
    opcode_space: Annotated[OpcodeSpaceDeclaration, Child(".")]
    page_table: Annotated[PageTableDeclaration, Child(".")]
    size: Annotated[SizeDeclaration, Child(".")]
    trigger_slot: Annotated[TriggerSlotDeclaration, Child(".")]
    control_registers: Annotated[ControlRegisterCollectionDeclaration, Child("control_registers")]
    cpuid: Annotated[CpuidClassCollectionDeclaration, Child("cpuid")]
    ea: Annotated[EaProfileCollectionDeclaration, Child("ea")]
    event: Annotated[ProcessorEventDirectoryDeclaration, Child("event")]
    extensions: Annotated[ExtensionCollectionDeclaration, Child("extensions")]
    instructions: Annotated[InstructionCollectionDeclaration, Child("instructions")]
    registers: Annotated[RegisterDirectoryDeclaration, Child("registers")]
    stack_records: Annotated[StackRecordCollectionDeclaration, Child("stack_records")]
    state_records: Annotated[StateRecordCollectionDeclaration, Child("state_records")]
