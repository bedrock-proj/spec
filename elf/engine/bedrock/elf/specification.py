"""ElfAbi: the ELF ABI specification `elf/`."""

from bedrock.declaration.tree.node.group import GroupNode
from bedrock.elf.code_model import CodeModels
from bedrock.elf.dwarf import Dwarf
from bedrock.elf.got import Got
from bedrock.elf.header import Header
from bedrock.elf.plt import Plt
from bedrock.elf.properties import Properties
from bedrock.elf.relocation import Relocations
from bedrock.elf.section_flags import SectionFlags
from bedrock.elf.tls import Tls
from bedrock.elf.tls.control_block import ThreadControlBlock
from bedrock.elf.tls.descriptor import TlsDescriptor
from bedrock.specification import Isa


class ElfAbi(GroupNode):
    directory_name = "elf"
    owns_contents = True
    requires = (Isa,)
    contents = (
        Relocations,
        CodeModels,
        Header,
        Got,
        Plt,
        Tls,
        TlsDescriptor,
        ThreadControlBlock,
        Dwarf,
        Properties,
        SectionFlags,
    )
