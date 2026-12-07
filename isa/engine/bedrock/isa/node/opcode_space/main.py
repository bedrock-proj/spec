"""`opcode_space.yaml` as a node: the opcode spaces and the decoding events."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Self

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.opcode_space.main import OpcodeSpaceDeclaration
from bedrock.isa.node.event.main import ProcessorEventNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class OpcodeSpaceNode(Node):
    """The opcode spaces: `#<name>` is a space its header chooses, or one a header and a class number choose."""

    declaration: OpcodeSpaceDeclaration

    def find_member(self, names: Sequence[str], tree: "SpecificationTree") -> Declaration | None:
        if len(names) != 1:
            return None
        return self.declaration.spaces.get(names[0]) or self.declaration.classed.spaces.get(names[0])

    @property
    def references(self) -> Iterator[NodeReference]:
        events = self.declaration.events
        for event in (
            events.default,
            events.reserved_value,
            events.unavailable,
            events.operand_relation,
            events.truncated,
        ):
            yield NodeReference(event, nodes=(ProcessorEventNode,))

    @classmethod
    def of(cls, declaration: OpcodeSpaceDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
