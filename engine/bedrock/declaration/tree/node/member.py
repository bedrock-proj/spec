"""MemberNode: a named part inside a declaration file, such as a list element, an object key, a field or a value."""

from typing import ClassVar

from pydantic import BaseModel

from bedrock.declaration.member import MemberMixin
from bedrock.declaration.tree.node import Node


class MemberNode[M: MemberMixin](Node):
    inner: ClassVar[bool] = True

    def __init__(self, content: M, parent: Node, *, owner: Node | None = None) -> None:
        super().__init__(content.name, parent, owner=owner)
        self.content = content

    @classmethod
    def add_members(cls, parent: Node, value: object) -> None:
        """Add a node for each named part of `value` under the nearest named part that holds it, or under `parent`."""
        holder = MemberNode(value, parent) if isinstance(value, MemberMixin) else parent
        if isinstance(value, BaseModel):
            for field_name in type(value).model_fields:
                cls.add_members(holder, getattr(value, field_name))
        elif isinstance(value, tuple | list):
            for item in value:
                cls.add_members(holder, item)
