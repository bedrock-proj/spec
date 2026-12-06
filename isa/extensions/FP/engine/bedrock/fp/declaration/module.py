"""`isa/extensions/FP/`: the FP module."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.fp.declaration.ea.profile_collection import EaProfileCollectionDeclaration
from bedrock.fp.declaration.float_condition import FloatConditionDeclaration
from bedrock.fp.declaration.instruction.collection import InstructionCollectionDeclaration
from bedrock.fp.declaration.register.extension_directory import ExtensionRegisterDirectoryDeclaration
from bedrock.fp.declaration.size.main import SizeDeclaration
from bedrock.isa.declaration.cpuid.index_collection import CpuidIndexCollectionDeclaration
from bedrock.isa.declaration.event.extension_directory import ExtensionProcessorEventDirectoryDeclaration
from bedrock.isa.declaration.extension import ExtensionDeclaration
from bedrock.isa.declaration.state_record.collection import StateRecordCollectionDeclaration


class ModuleDeclaration(DirectoryDeclaration):
    """The FP module: every file under `isa/extensions/FP/`."""

    FILE = None

    extension: Annotated[ExtensionDeclaration, Child(".")]
    float_condition: Annotated[FloatConditionDeclaration, Child(".")]
    size: Annotated[SizeDeclaration, Child(".")]
    cpuid: Annotated[CpuidIndexCollectionDeclaration, Child("cpuid")]
    ea: Annotated[EaProfileCollectionDeclaration, Child("ea")]
    event: Annotated[ExtensionProcessorEventDirectoryDeclaration, Child("event")]
    instructions: Annotated[InstructionCollectionDeclaration, Child("instructions")]
    registers: Annotated[ExtensionRegisterDirectoryDeclaration, Child("registers")]
    state_records: Annotated[StateRecordCollectionDeclaration, Child("state_records")]
