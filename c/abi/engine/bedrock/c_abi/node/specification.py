"""`c/abi/` as the root node, and the entry point that builds and checks it."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.c_abi.declaration.specification import SpecificationDeclaration
from bedrock.c_abi.node.atomics import AtomicsNode
from bedrock.c_abi.node.call_relocation import CallRelocationNode
from bedrock.c_abi.node.helper import RuntimeHelperNode
from bedrock.c_abi.node.memory_order import CMemoryOrdersNode
from bedrock.c_abi.node.registers.main import CallRegistersNode
from bedrock.c_abi.node.stack import CallStackNode
from bedrock.c_abi.node.types import CTypesNode
from bedrock.node.failure import NodeFailure
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node
from bedrock.node.tree import SpecificationTree


@dataclass(slots=True, kw_only=True)
class SpecificationNode(Node[SpecificationDeclaration]):
    """`c/abi`: the files of the C ABI, each under the literal path part its field's mark reads it from."""

    atomics: AtomicsNode
    call_relocation: CallRelocationNode
    memory_order: CMemoryOrdersNode
    stack: CallStackNode
    types: CTypesNode
    helpers: ItemCollectionNode[RuntimeHelperNode]
    registers: CallRegistersNode

    @property
    def children(self) -> Mapping[str, Node]:
        return {
            "atomics": self.atomics,
            "call_relocation": self.call_relocation,
            "memory_order": self.memory_order,
            "stack": self.stack,
            "types": self.types,
            "helpers": self.helpers,
            "registers": self.registers,
        }

    def check(self, tree: SpecificationTree) -> Iterator[NodeFailure]:
        """Every C type a helper returns or takes is the `name` of a type in `types.yaml` (D15)."""
        names = {type_.name for type_ in self.types.declaration.types}
        for helper in self.helpers.items.values():
            unknown = [
                type_ for type_ in (helper.declaration.returns, *helper.declaration.parameters) if type_ not in names
            ]
            if unknown:
                message = f"{list(dict.fromkeys(unknown))} are no names of C types"
                yield NodeFailure(helper.make_file(helper.declaration).path, "c_type_unresolved", message)

    @classmethod
    def of(cls, declaration: SpecificationDeclaration, directory: Path) -> Self:
        """The node of the C ABI `declaration`, read at `directory`."""
        return cls(
            name="c/abi",
            directory=directory,
            module=None,
            declaration=declaration,
            atomics=AtomicsNode.of(declaration.atomics, "atomics", directory, None),
            call_relocation=CallRelocationNode.of(declaration.call_relocation, "call_relocation", directory, None),
            memory_order=CMemoryOrdersNode.of(declaration.memory_order, "memory_order", directory, None),
            stack=CallStackNode.of(declaration.stack, "stack", directory, None),
            types=CTypesNode.of(declaration.types, "types", directory, None),
            helpers=ItemCollectionNode.of(
                declaration.helpers, "helpers", directory / "helpers", None, RuntimeHelperNode.of
            ),
            registers=CallRegistersNode.of(declaration.registers, "registers", directory / "registers", None),
        )

    @classmethod
    def build_tree(
        cls, declaration: SpecificationDeclaration, directory: Path, elf: SpecificationTree
    ) -> SpecificationTree:
        """`elf`, the tree of `isa` and `elf`, with the C ABI `declaration`, read at `directory`, added as the root
        `c/abi` and frozen.

        Two stages run, each to its end, and a stage that fails raises `SpecificationTreeError` with the failures of
        every file (ADR 0058): resolving every reference of the C ABI files, seen from everywhere, and the checks that
        look into other files.
        """
        elf.add_root("c/abi", cls.of(declaration, directory))
        elf.freeze("c/abi")
        elf.check_references_from_everywhere("c/abi")
        elf.check_nodes("c/abi")
        return elf
