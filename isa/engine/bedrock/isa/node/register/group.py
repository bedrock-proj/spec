"""A register group directory as a node: the group and its registers, with those extensions add to it."""

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Self

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.set import ScalarSetDeclaration
from bedrock.isa.declaration.register.group import RegisterGroupDeclaration
from bedrock.isa.declaration.register.main import GenericRegisterDeclaration
from bedrock.isa.declaration.size.operand import GenericOperandSizeDeclaration
from bedrock.isa.node.register.group_augmentation import RegisterGroupAugmentation
from bedrock.isa.node.register.main import RegisterNode
from bedrock.node.failure import NodeFailure
from bedrock.node.file import NodeFile
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class RegisterGroupNode(Node):
    """A register group: `declaration` is its `group.yaml`, `register_list` the list file beside it. `registers` are its
    own, then those of each augmentation in module order."""

    declaration: RegisterGroupDeclaration
    register_list: GenericItemCollectionDeclaration[DirectoryDeclaration]
    registers: Mapping[str, RegisterNode]
    augmentations: tuple[RegisterGroupAugmentation, ...] = ()

    @property
    def children(self) -> Mapping[str, Node]:
        return self.registers

    def augment(self, augmentations: Sequence[RegisterGroupAugmentation]) -> Self:
        """This group with the registers of `augmentations` after its own. A name it already has keeps its first
        register; `check_repeated_names` reports it."""
        registers = dict(self.registers)
        for augmentation in augmentations:
            for name, register in augmentation.registers.items():
                registers.setdefault(name, register)
        return replace(self, registers=registers, augmentations=(*self.augmentations, *augmentations))

    def check_repeated_names(self, augmentations: Sequence[RegisterGroupAugmentation]) -> Iterator[NodeFailure]:
        """A failure for each name an augmentation repeats, of this group or of an augmentation before it, in the
        augmentation's list file."""
        names = set(self.registers)
        for augmentation in augmentations:
            for name in augmentation.registers:
                if name in names:
                    yield NodeFailure(
                        augmentation.files[-1].path, "augment_repeated", f"the group already has a register {name}"
                    )
                names.add(name)

    def expand(self, members: ScalarSetDeclaration[str], scope: frozenset[Path] | None) -> tuple[list[str], list[str]]:
        """The names of the registers `members` names, in the group's order, and the names it names that the group
        lacks, as a module whose scope is `scope` sees the group: a register an extension adds is seen only from the
        modules that see that extension. With `scope` `None`, as from an ABI, every register is seen."""
        seen = [name for name, register in self.registers.items() if register.is_seen_from(scope)]
        return members.expand(seen)

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        yield self.make_file(self.register_list)
        for augmentation in self.augmentations:
            yield from augmentation.files

    @property
    def references(self) -> Iterator[NodeReference]:
        if isinstance(self.declaration.width, SpecificationReferenceDeclaration):
            yield NodeReference(self.declaration.width, members=(GenericOperandSizeDeclaration,))

    @classmethod
    def of(
        cls,
        declaration: RegisterGroupDeclaration,
        registers: GenericItemCollectionDeclaration[GenericRegisterDeclaration[object]],
        name: str,
        directory: Path,
        module: Path | None,
    ) -> Self:
        """The node of the group `declaration` and its list file `registers`, read at `directory`."""
        nodes: dict[str, RegisterNode] = {}
        for item, register in registers.items.items():
            nodes.update(RegisterNode.expand_template(register, item, directory / item, module))
        return cls(
            name=name,
            directory=directory,
            module=module,
            declaration=declaration,
            register_list=registers,
            registers=nodes,
        )
