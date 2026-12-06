"""`isa/extensions/CFI/`: what CFI adds there."""

from typing import Annotated

from bedrock.cfi.declaration.control_register_fragment_collection import ControlRegisterFragmentCollectionDeclaration
from bedrock.cfi.declaration.event.extension_directory import ProcessorEventExtensionDirectoryDeclaration
from bedrock.cfi.declaration.landing import ControlTransferLandingDeclaration
from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.instruction.collection import InstructionCollectionDeclaration
from bedrock.isa.declaration.register.extension_directory import RegisterExtensionDirectoryDeclaration
from bedrock.isa.declaration.stack_record.collection import StackRecordCollectionDeclaration
from bedrock.isa.declaration.state_record.collection import StateRecordCollectionDeclaration


class ModuleDeclaration(DirectoryDeclaration):
    """What CFI adds in its directory: every file under `isa/extensions/CFI/` but `extension.yaml`, which is read
    from the base module's list of extensions."""

    FILE = None

    landing: Annotated[ControlTransferLandingDeclaration, Child(".")]
    control_registers: Annotated[ControlRegisterFragmentCollectionDeclaration, Child("control_registers")]
    event: Annotated[ProcessorEventExtensionDirectoryDeclaration, Child("event")]
    instructions: Annotated[InstructionCollectionDeclaration, Child("instructions")]
    registers: Annotated[RegisterExtensionDirectoryDeclaration, Child("registers")]
    stack_records: Annotated[StackRecordCollectionDeclaration, Child("stack_records")]
    state_records: Annotated[StateRecordCollectionDeclaration, Child("state_records")]
