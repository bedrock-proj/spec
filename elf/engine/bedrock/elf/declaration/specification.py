"""`elf/`: the ELF ABI."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.elf.declaration.code_model_collection import CodeModelCollectionDeclaration
from bedrock.elf.declaration.dwarf import DwarfDeclaration
from bedrock.elf.declaration.got import GotDeclaration
from bedrock.elf.declaration.header import ElfHeaderDeclaration
from bedrock.elf.declaration.plt import PltDeclaration
from bedrock.elf.declaration.properties import ProgramPropertiesDeclaration
from bedrock.elf.declaration.relocation.collection import RelocationCollectionDeclaration
from bedrock.elf.declaration.section_flags import SectionFlagsDeclaration
from bedrock.elf.declaration.tcb import TcbDeclaration
from bedrock.elf.declaration.tls import TlsDeclaration
from bedrock.elf.declaration.tlsdesc import TlsDescriptorDeclaration


class SpecificationDeclaration(DirectoryDeclaration):
    """The ELF ABI: every file under `elf/` outside its `engine/`."""

    FILE = None

    dwarf: Annotated[DwarfDeclaration, Child(".")]
    got: Annotated[GotDeclaration, Child(".")]
    header: Annotated[ElfHeaderDeclaration, Child(".")]
    plt: Annotated[PltDeclaration, Child(".")]
    properties: Annotated[ProgramPropertiesDeclaration, Child(".")]
    section_flags: Annotated[SectionFlagsDeclaration, Child(".")]
    tcb: Annotated[TcbDeclaration, Child(".")]
    tls: Annotated[TlsDeclaration, Child(".")]
    tlsdesc: Annotated[TlsDescriptorDeclaration, Child(".")]
    code_models: Annotated[CodeModelCollectionDeclaration, Child("code_models")]
    relocations: Annotated[RelocationCollectionDeclaration, Child("relocations")]
