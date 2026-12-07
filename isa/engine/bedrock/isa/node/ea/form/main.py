"""`form.yaml` under `ea/<profile>/` as a node: an effective-address form."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Self

from bedrock.isa.declaration.ea.form.main import GenericEaFormDeclaration
from bedrock.isa.declaration.size.set import SizeSetDeclaration
from bedrock.isa.node.field_table import FieldTableNode
from bedrock.isa.node.register.group import RegisterGroupNode
from bedrock.isa.node.register.main import RegisterNode
from bedrock.node.failure import NodeFailure
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class EaFormNode(Node):
    """An EA form: its fields select from register groups and size sets, and its address names registers."""

    declaration: GenericEaFormDeclaration[object]

    @property
    def references(self) -> Iterator[NodeReference]:
        for field in self.declaration.fields:
            if field.group is not None:
                yield NodeReference(field.group, nodes=(RegisterGroupNode,))
            if field.table is not None:
                yield NodeReference(field.table, nodes=(FieldTableNode,), members=(SizeSetDeclaration,))
        address = self.declaration.address
        if address is not None:
            for term in (address.base, address.index, address.segment):
                if term is not None and term.register_ is not None:
                    yield NodeReference(term.register_, nodes=(RegisterNode,))

    def check(self, tree: "SpecificationTree") -> Iterator[NodeFailure]:
        """A field's `allowed` names entries of its `table` (D24)."""
        path = self.make_file(self.declaration).path
        for field in self.declaration.fields:
            if field.table is None or not field.allowed:
                continue
            names = FieldTableNode.resolve_table_entry_names(field.table, tree)
            unknown = [name for name in field.allowed if name not in names]
            if unknown:
                message = f"field {field.name} allows {unknown}, which are not in its table"
                yield NodeFailure(path, "table_name", message, field.table.text)

    @classmethod
    def of(cls, declaration: GenericEaFormDeclaration[object], name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
