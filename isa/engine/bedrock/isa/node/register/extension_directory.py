"""`registers/` of an extension as a node: the register groups it adds, and the register formats it adds."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.register.collection import GenericRegisterCollectionDeclaration
from bedrock.isa.declaration.register.extension_group_collection import (
    GenericRegisterExtensionGroupCollectionDeclaration,
)
from bedrock.isa.declaration.register.extension_group_directory import (
    GenericRegisterExtensionGroupDirectoryDeclaration,
)
from bedrock.isa.declaration.register.format_collection import RegisterFormatCollectionDeclaration
from bedrock.isa.declaration.register.group_augments import RegisterGroupAugmentsDeclaration
from bedrock.isa.declaration.register.main import GenericRegisterDeclaration
from bedrock.isa.node.register.format import RegisterFormatNode
from bedrock.isa.node.register.group import RegisterGroupNode
from bedrock.isa.node.register.group_augmentation import RegisterGroupAugmentation
from bedrock.isa.node.register.main import RegisterNode
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node

type _GroupCollection = GenericRegisterExtensionGroupCollectionDeclaration[
    GenericRegisterExtensionGroupDirectoryDeclaration[
        GenericRegisterCollectionDeclaration[GenericRegisterDeclaration[object]]
    ]
]


@dataclass(frozen=True, slots=True, kw_only=True)
class RegisterExtensionDirectoryNode(Node):
    """The register groups an extension adds, by name, then `formats` when it adds formats. A group directory that
    adds registers to a base group is no node here: it is an augmentation of that group (ADR 0057), found by the base
    group's path."""

    declaration: DirectoryDeclaration
    group_list: _GroupCollection
    groups: Mapping[str, RegisterGroupNode]
    formats: ItemCollectionNode[RegisterFormatNode] | None = None

    @property
    def children(self) -> Mapping[str, Node]:
        return self.groups if self.formats is None else {**self.groups, "formats": self.formats}

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        yield self.make_file(self.group_list)

    @classmethod
    def of(
        cls,
        declaration: DirectoryDeclaration,
        groups: _GroupCollection,
        formats: RegisterFormatCollectionDeclaration | None,
        name: str,
        directory: Path,
        module: Path | None,
    ) -> tuple[Self, tuple[RegisterGroupAugmentation, ...]]:
        """The node of `declaration`, whose list file of groups is `groups` and whose formats are `formats`, read at
        `directory`; and the augmentations its group directories make of base groups."""
        nodes: dict[str, RegisterGroupNode] = {}
        augmentations: list[RegisterGroupAugmentation] = []
        for group_name, group in groups.items.items():
            place = directory / group_name
            if isinstance(group.group, RegisterGroupAugmentsDeclaration):
                registers: dict[str, RegisterNode] = {}
                for item, register in group.registers.items.items():
                    registers.update(RegisterNode.expand_template(register, item, place / item, module))
                files = (NodeFile(group.group, place, module), NodeFile(group.registers, place, module))
                augmentations.append(RegisterGroupAugmentation(group.group.augments, registers, files))
            else:
                nodes[group_name] = RegisterGroupNode.of(group.group, group.registers, group_name, place, module)
        format_node = (
            None
            if formats is None
            else ItemCollectionNode.of(formats, "formats", directory / "formats", module, RegisterFormatNode.of)
        )
        node = cls(
            name=name,
            directory=directory,
            module=module,
            declaration=declaration,
            group_list=groups,
            groups=nodes,
            formats=format_node,
        )
        return node, tuple(augmentations)
