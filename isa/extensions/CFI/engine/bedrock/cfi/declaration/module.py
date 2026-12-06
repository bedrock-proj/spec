"""`isa/extensions/CFI/`: the CFI module."""

from typing import Annotated

from bedrock.cfi.declaration.control_register_fragment_collection import ControlRegisterFragmentCollectionDeclaration
from bedrock.cfi.declaration.event.extension_directory import ExtensionProcessorEventDirectoryDeclaration
from bedrock.cfi.declaration.landing import ControlTransferLandingDeclaration
from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.extension import ExtensionDeclaration
from bedrock.isa.declaration.instruction.collection import InstructionCollectionDeclaration
from bedrock.isa.declaration.register.extension_directory import ExtensionRegisterDirectoryDeclaration
from bedrock.isa.declaration.stack_record.collection import StackRecordCollectionDeclaration
from bedrock.isa.declaration.state_record.collection import StateRecordCollectionDeclaration


class ModuleDeclaration(DirectoryDeclaration):
    """The CFI module: every file under `isa/extensions/CFI/`."""

    FILE = None

    extension: Annotated[ExtensionDeclaration, Child(".")]
    landing: Annotated[ControlTransferLandingDeclaration, Child(".")]
    control_registers: Annotated[ControlRegisterFragmentCollectionDeclaration, Child("control_registers")]
    event: Annotated[ExtensionProcessorEventDirectoryDeclaration, Child("event")]
    instructions: Annotated[InstructionCollectionDeclaration, Child("instructions")]
    registers: Annotated[ExtensionRegisterDirectoryDeclaration, Child("registers")]
    stack_records: Annotated[StackRecordCollectionDeclaration, Child("stack_records")]
    state_records: Annotated[StateRecordCollectionDeclaration, Child("state_records")]
