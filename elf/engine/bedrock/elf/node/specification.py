"""`elf/` as the root node, and the entry point that builds and checks it."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.elf.declaration.specification import SpecificationDeclaration
from bedrock.elf.node.code_model import CodeModelNode
from bedrock.elf.node.dwarf import DwarfNode
from bedrock.elf.node.got import GotNode
from bedrock.elf.node.header import ElfHeaderNode
from bedrock.elf.node.plt import PltNode
from bedrock.elf.node.properties import ProgramPropertiesNode
from bedrock.elf.node.relocation.main import RelocationNode
from bedrock.elf.node.section_flags import SectionFlagsNode
from bedrock.elf.node.tcb import TcbNode
from bedrock.elf.node.tls import TlsNode
from bedrock.elf.node.tlsdesc import TlsDescriptorNode
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node
from bedrock.node.tree import SpecificationTree


@dataclass(slots=True, kw_only=True)
class SpecificationNode(Node[SpecificationDeclaration]):
    """`elf`: the files of the ELF ABI, each under the literal path part its field's mark reads it from."""

    dwarf: DwarfNode
    got: GotNode
    header: ElfHeaderNode
    plt: PltNode
    properties: ProgramPropertiesNode
    section_flags: SectionFlagsNode
    tcb: TcbNode
    tls: TlsNode
    tlsdesc: TlsDescriptorNode
    code_models: ItemCollectionNode[CodeModelNode]
    relocations: ItemCollectionNode[RelocationNode]

    @property
    def children(self) -> Mapping[str, Node]:
        return {
            "dwarf": self.dwarf,
            "got": self.got,
            "header": self.header,
            "plt": self.plt,
            "properties": self.properties,
            "section_flags": self.section_flags,
            "tcb": self.tcb,
            "tls": self.tls,
            "tlsdesc": self.tlsdesc,
            "code_models": self.code_models,
            "relocations": self.relocations,
        }

    @classmethod
    def of(cls, declaration: SpecificationDeclaration, directory: Path) -> Self:
        """The node of the ELF ABI `declaration`, read at `directory`."""
        return cls(
            name="elf",
            directory=directory,
            module=None,
            declaration=declaration,
            dwarf=DwarfNode.of(declaration.dwarf, "dwarf", directory, None),
            got=GotNode.of(declaration.got, "got", directory, None),
            header=ElfHeaderNode.of(declaration.header, "header", directory, None),
            plt=PltNode.of(declaration.plt, "plt", directory, None),
            properties=ProgramPropertiesNode.of(declaration.properties, "properties", directory, None),
            section_flags=SectionFlagsNode.of(declaration.section_flags, "section_flags", directory, None),
            tcb=TcbNode.of(declaration.tcb, "tcb", directory, None),
            tls=TlsNode.of(declaration.tls, "tls", directory, None),
            tlsdesc=TlsDescriptorNode.of(declaration.tlsdesc, "tlsdesc", directory, None),
            code_models=ItemCollectionNode.of(
                declaration.code_models, "code_models", directory / "code_models", None, CodeModelNode.of
            ),
            relocations=ItemCollectionNode.of(
                declaration.relocations, "relocations", directory / "relocations", None, RelocationNode.of
            ),
        )

    @classmethod
    def build_tree(
        cls, declaration: SpecificationDeclaration, directory: Path, isa: SpecificationTree
    ) -> SpecificationTree:
        """`isa` with the ELF ABI `declaration`, read at `directory`, added as the root `elf` and frozen.

        Two stages run, each to its end, and a stage that fails raises `SpecificationTreeError` with the failures of
        every file (ADR 0058): resolving every reference of the ELF files, seen from everywhere, and the checks that
        look into other files.
        """
        isa.add_root("elf", cls.of(declaration, directory))
        isa.freeze("elf")
        isa.check_references_from_everywhere("elf")
        isa.check_nodes("elf")
        return isa
