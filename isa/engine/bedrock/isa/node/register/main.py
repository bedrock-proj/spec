"""`register.yaml` as nodes: one register, or one node for each register a placeholder numbers."""

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from typing import TYPE_CHECKING

from bedrock.declaration.layout.field.main import GenericBitLayoutFieldDeclaration
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.register.main import GenericRegisterDeclaration
from bedrock.isa.node.bit_layout import NodeBitLayout
from bedrock.isa.node.control_register import ControlRegisterNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class RegisterNode(Node):
    """A register. A register that `array` numbers (`R{n}`) is one node for each number, named with the number in
    place of its placeholder (`R0`); they share the declaration and the directory. `#<field>` is a field of its
    layout."""

    declaration: GenericRegisterDeclaration[object]

    def find_member(self, names: Sequence[str], tree: "SpecificationTree") -> Declaration | None:
        layout = self.declaration.layout
        return None if layout is None else NodeBitLayout(layout).find_member(names, tree)

    @property
    def references(self) -> Iterator[NodeReference]:
        declaration = self.declaration
        if declaration.layout is not None:
            yield from NodeBitLayout(declaration.layout).references
        if isinstance(declaration.reset, SpecificationReferenceDeclaration):
            yield NodeReference(declaration.reset, nodes=(ControlRegisterNode,))
        if declaration.availability is not None:
            yield NodeReference(declaration.availability, members=(GenericBitLayoutFieldDeclaration,))

    @classmethod
    def expand_template(
        cls, declaration: GenericRegisterDeclaration[object], name: str, directory: Path, module: Path | None
    ) -> Mapping[str, "RegisterNode"]:
        """The nodes of `declaration`, read at `directory` under the name `name`, by their names in order: one, or one
        for each combination of its placeholders' numbers."""
        if declaration.array is None:
            return {name: cls(name=name, directory=directory, module=module, declaration=declaration)}
        placeholders = list(declaration.array.items())
        numbers = [
            range(bounds.start, (bounds.start if bounds.end is None else bounds.end) + 1) for _, bounds in placeholders
        ]
        nodes: dict[str, RegisterNode] = {}
        for combination in product(*numbers):
            expanded = name
            for (placeholder, _), number in zip(placeholders, combination, strict=True):
                expanded = expanded.replace(f"{{{placeholder}}}", str(number))
            nodes[expanded] = cls(name=expanded, directory=directory, module=module, declaration=declaration)
        return nodes
