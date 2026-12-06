"""`c/abi/`: the C ABI."""

from typing import Annotated

from bedrock.c_abi.declaration.atomics import AtomicsDeclaration
from bedrock.c_abi.declaration.call_relocation import CallRelocationDeclaration
from bedrock.c_abi.declaration.helper_collection import HelperCollectionDeclaration
from bedrock.c_abi.declaration.memory_order import CMemoryOrdersDeclaration
from bedrock.c_abi.declaration.registers.main import CallRegistersDeclaration
from bedrock.c_abi.declaration.stack import CallStackDeclaration
from bedrock.c_abi.declaration.types import CTypesDeclaration
from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration


class SpecificationDeclaration(DirectoryDeclaration):
    """The C ABI: every file under `c/abi/` outside its `engine/`."""

    FILE = None

    atomics: Annotated[AtomicsDeclaration, Child(".")]
    call_relocation: Annotated[CallRelocationDeclaration, Child(".")]
    memory_order: Annotated[CMemoryOrdersDeclaration, Child(".")]
    stack: Annotated[CallStackDeclaration, Child(".")]
    types: Annotated[CTypesDeclaration, Child(".")]
    helpers: Annotated[HelperCollectionDeclaration, Child("helpers")]
    registers: Annotated[CallRegistersDeclaration, Child("registers")]
