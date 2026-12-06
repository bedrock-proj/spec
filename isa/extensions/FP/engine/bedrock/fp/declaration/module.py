"""`isa/extensions/FP/`: what FP adds there."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.fp.declaration.ea.profile_collection import EaProfileCollectionDeclaration
from bedrock.fp.declaration.float_condition import FloatConditionDeclaration
from bedrock.fp.declaration.instruction.collection import InstructionCollectionDeclaration
from bedrock.fp.declaration.register.extension_directory import RegisterExtensionDirectoryDeclaration
from bedrock.fp.declaration.size.main import SizeDeclaration
from bedrock.isa.declaration.cpuid.index_collection import CpuidIndexCollectionDeclaration
from bedrock.isa.declaration.event.extension_directory import ProcessorEventExtensionDirectoryDeclaration
from bedrock.isa.declaration.state_record.collection import StateRecordCollectionDeclaration


class ModuleDeclaration(DirectoryDeclaration):
    """What FP adds in its directory: every file under `isa/extensions/FP/` but `extension.yaml`, which is read
    from the base module's list of extensions."""

    FILE = None

    float_condition: Annotated[FloatConditionDeclaration, Child(".")]
    size: Annotated[SizeDeclaration, Child(".")]
    cpuid: Annotated[CpuidIndexCollectionDeclaration, Child("cpuid")]
    ea: Annotated[EaProfileCollectionDeclaration, Child("ea")]
    event: Annotated[ProcessorEventExtensionDirectoryDeclaration, Child("event")]
    instructions: Annotated[InstructionCollectionDeclaration, Child("instructions")]
    registers: Annotated[RegisterExtensionDirectoryDeclaration, Child("registers")]
    state_records: Annotated[StateRecordCollectionDeclaration, Child("state_records")]
