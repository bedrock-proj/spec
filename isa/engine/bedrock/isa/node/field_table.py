"""A file whose entries a form field's `table` names: the names a table field or an alias takes."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Generic

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.size.set import SizeSetDeclaration
from bedrock.node.main import DeclarationT, Node

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(slots=True, kw_only=True)
class FieldTableNode(Node[DeclarationT], Generic[DeclarationT]):  # noqa: UP046
    """A table a field's `table` names without members: its entries by name, in table order (D11, D24, D25). A size
    set, the other thing `table` names, is a member of a size file."""

    @property
    def entry_names(self) -> Sequence[str]:
        """The names of the entries, in table order."""
        raise NotImplementedError

    @staticmethod
    def resolve_table_entry_names(table: SpecificationReferenceDeclaration, tree: "SpecificationTree") -> Sequence[str]:
        """The entry names of what `table` names: the sizes of a size set in its order, or the entries of a table."""
        if table.members:
            return list(tree.resolve_member(table, SizeSetDeclaration).encodings)
        return tree.resolve(table, FieldTableNode).entry_names
