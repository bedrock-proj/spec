"""MemberNode: a named part inside a declaration file, such as a list element, an object key, a field or a value."""

from collections.abc import Mapping
from typing import ClassVar

from bedrock.declaration.content import iter_parts
from bedrock.declaration.member import MemberMixin
from bedrock.declaration.tree.node import Node


class MemberNode[M: MemberMixin](Node):
    inner: ClassVar[bool] = True

    def __init__(self, content: M, parent: Node, *, owner: Node | None = None) -> None:
        super().__init__(content.name, parent, owner=owner)
        self.content = content

    @classmethod
    def add_members(cls, parent: Node, value: object, owners: Mapping[tuple[str, ...], Node] | None = None) -> None:
        """Add a node for each named part of `value` under the nearest named part that holds it, or under `parent`.

        A member belongs to the owner that `owners` gives for its name chain, or else to the owner of what holds it.
        """
        cls._add(parent, value, owners or {}, ())

    @classmethod
    def _add(cls, parent: Node, value: object, owners: Mapping[tuple[str, ...], Node], chain: tuple[str, ...]) -> None:
        holder = parent
        if isinstance(value, MemberMixin):
            chain = (*chain, value.name)
            holder = MemberNode(value, parent, owner=owners.get(chain))
        for part in iter_parts(value):
            cls._add(holder, part, owners, chain)
