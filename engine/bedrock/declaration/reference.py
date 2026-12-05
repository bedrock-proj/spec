"""Reference: a path in a declaration to a node, or to a member's content, of the kinds that its type argument names."""

from types import UnionType
from typing import Union, cast, get_args, get_origin

from pydantic import GetCoreSchemaHandler
from pydantic_core import CoreSchema, core_schema

from bedrock.declaration.member import MemberMixin
from bedrock.declaration.path import Path
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.member import MemberNode


class Reference[T]:
    """`T` is a class, or a union of classes, each a `Node` or a `MemberMixin`; `resolve` finds what the path names."""

    def __init__(self, path: Path, kinds: tuple[type, ...]) -> None:
        self.path = path
        self.kinds = kinds
        self._target: object | None = None

    def resolve(self, root: Node) -> None:
        """Find the node that the path names under `root` and keep it, or its member's content, as the target."""
        if self._target is not None:
            raise RuntimeError(f"the reference to {self.path} is resolved already")
        self._target = self._match(root.find_node(self.path))

    @property
    def target(self) -> T:
        if self._target is None:
            raise RuntimeError(f"the reference to {self.path} is not resolved yet")
        # The target matched one of the kinds, and the kinds are the classes of T.
        return cast(T, self._target)

    def _match(self, node: Node) -> object:
        for kind in self.kinds:
            if isinstance(node, kind):
                return node
            if isinstance(node, MemberNode) and isinstance(node.content, kind):
                return node.content
        names = " or ".join(kind.__name__ for kind in self.kinds)
        raise TypeError(f"{self.path} names a {type(node).__name__}, not a {names}")

    @classmethod
    def __get_pydantic_core_schema__(cls, source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
        kinds = _list_kinds(source)
        return core_schema.no_info_after_validator_function(
            lambda text: cls(Path.parse(text), kinds), core_schema.str_schema(strict=True)
        )


def _list_kinds(source: object) -> tuple[type, ...]:
    """The classes in the type argument of `source`, such as `Reference[Register | ControlRegister]`."""
    argument = get_args(source)[0]
    kinds = get_args(argument) if get_origin(argument) in (Union, UnionType) else (argument,)
    for kind in kinds:
        if not (isinstance(kind, type) and issubclass(kind, Node | MemberMixin)):
            raise TypeError(f"{kind} is neither a node class nor a member class")
    return kinds
