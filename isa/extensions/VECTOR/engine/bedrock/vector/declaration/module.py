"""`isa/extensions/VECTOR/`: what VECTOR adds there."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.cpuid.index_collection import CpuidIndexCollectionDeclaration
from bedrock.isa.declaration.ea.profile_collection import EaProfileCollectionDeclaration
from bedrock.isa.declaration.event.extension_directory import ExtensionProcessorEventDirectoryDeclaration
from bedrock.isa.declaration.register.extension_directory import ExtensionRegisterDirectoryDeclaration
from bedrock.isa.declaration.state_record.collection import StateRecordCollectionDeclaration
from bedrock.vector.declaration.instruction.collection import InstructionCollectionDeclaration
from bedrock.vector.declaration.size.main import SizeDeclaration


class ModuleDeclaration(DirectoryDeclaration):
    """What VECTOR adds in its directory: every file under `isa/extensions/VECTOR/` but `extension.yaml`, which is read
    from the base module's list of extensions."""

    FILE = None

    size: Annotated[SizeDeclaration, Child(".")]
    cpuid: Annotated[CpuidIndexCollectionDeclaration, Child("cpuid")]
    ea: Annotated[EaProfileCollectionDeclaration, Child("ea")]
    event: Annotated[ExtensionProcessorEventDirectoryDeclaration, Child("event")]
    instructions: Annotated[InstructionCollectionDeclaration, Child("instructions")]
    registers: Annotated[ExtensionRegisterDirectoryDeclaration, Child("registers")]
    state_records: Annotated[StateRecordCollectionDeclaration, Child("state_records")]
