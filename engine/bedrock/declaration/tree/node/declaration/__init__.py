"""DeclarationNode: a node with a declaration file of its own, and the content parsed from that file."""

from typing import ClassVar, Self, cast, get_args

from pydantic import BaseModel

from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.declaration.array_index import ArrayIndex
from bedrock.declaration.tree.node.declaration.source import Source
from bedrock.declaration.tree.node.member import MemberNode


class DeclarationNode[C: BaseModel = BaseModel](Node):
    file_name: ClassVar[str]
    merges: ClassVar[bool] = False
    """Whether an extension's declaration adds to the base declaration of the same name."""
    content_type: ClassVar[type[BaseModel]]
    """The content model: the type parameter of the class, such as `FileDeclarationNode[MemoryOrderTable]`."""

    def __init__(
        self, name: str, parent: Node, *, owner: Node | None = None, array_index: ArrayIndex | None = None
    ) -> None:
        super().__init__(name, parent, owner=owner)
        self.array_index = array_index
        self.sources: list[Source] = []
        """The files that declare this node: its own file first, then the files that extensions add to it."""
        self._content: C

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        for base in getattr(cls, "__orig_bases__", ()):
            arguments = get_args(base)
            if arguments and isinstance(arguments[0], type) and issubclass(arguments[0], BaseModel):
                cls.content_type = arguments[0]

    @classmethod
    def find_merge_target(cls, base: Node | None, name: str) -> Self | None:
        """The base declaration that an extension's declaration `name` adds to, if this class merges and it exists."""
        target = base.get_child(name) if cls.merges and base is not None else None
        return target if isinstance(target, cls) else None

    def parse_content(self) -> None:
        """Parse the declaration file into `content` and add a member node for each named part of it."""
        if not hasattr(type(self), "content_type"):
            raise TypeError(f"{type(self).__name__} has no content model")
        if len(self.sources) != 1:
            raise ValueError(
                f"{self.compute_path()} has {len(self.sources)} files, and how to merge its files is not set"
            )
        # content_type is the type argument C of this class, so the parsed model is a C.
        self._content = cast(C, self.content_type.model_validate(self.sources[0].document))
        MemberNode.add_members(self, self._content)

    @property
    def content(self) -> C:
        """The content that `parse_content` parsed."""
        return self._content
