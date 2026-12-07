"""`memory_order.yaml` as a node: the table of memory orders."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Self

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.memory_order import MemoryOrderDeclaration
from bedrock.isa.node.field_table import FieldTableNode

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class MemoryOrderNode(FieldTableNode):
    """The memory orders, a table that memory order fields name; `#<name>` is an order."""

    declaration: MemoryOrderDeclaration

    @property
    def entry_names(self) -> Sequence[str]:
        return [order.name for order in self.declaration.orders]

    def find_member(self, names: Sequence[str], tree: "SpecificationTree") -> Declaration | None:
        orders = [order for order in self.declaration.orders if [order.name] == list(names)]
        return orders[0] if orders else None

    @classmethod
    def of(cls, declaration: MemoryOrderDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
