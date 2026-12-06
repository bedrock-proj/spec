"""DeclarationNode: a node with a declaration file of its own, and the content parsed from that file."""

from typing import ClassVar, Self, cast, get_args

from pydantic import BaseModel

from bedrock.declaration.content import walk_content
from bedrock.declaration.merge import merge_documents
from bedrock.declaration.reference import Reference
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.declaration.array_index import ArrayIndex
from bedrock.declaration.tree.node.declaration.source import Source
from bedrock.declaration.tree.node.member import MemberNode
from bedrock.declaration.unparsed import Unparsed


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
        self._content: C | None = None

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        for base in getattr(cls, "__orig_bases__", ()):
            arguments = get_args(base)
            if arguments and isinstance(arguments[0], type) and issubclass(arguments[0], BaseModel):
                cls.content_type = arguments[0]
        if hasattr(cls, "file_name") and not hasattr(cls, "content_type"):
            raise TypeError(f"{cls.__name__} declares {cls.file_name} but has no content model")

    @classmethod
    def find_merge_target(cls, base: Node | None, name: str) -> Self | None:
        """The base declaration that an extension's declaration `name` adds to, if this class merges and it exists."""
        target = base.get_child(name) if cls.merges and base is not None else None
        return target if isinstance(target, cls) else None

    def parse_content(self) -> None:
        """Parse the declaration files into `content` and add a member node for each named part of it."""
        if len(self.sources) > 1 and not self.merges:
            raise ValueError(f"{self.compute_path()} has {len(self.sources)} files, and its class does not merge")
        if self.content_type is Unparsed:
            # content_type is the type argument C of this class, so the unparsed model is a C.
            self._content = cast(C, Unparsed(documents=tuple(source.document for source in self.sources)))
            return
        document = self.sources[0].document
        owners: dict[tuple[str, ...], Node] = {}
        for source in self.sources[1:]:
            merged = merge_documents(self.content_type, document, source.document)
            document = merged.document
            owners.update((chain, source.owner) for chain in merged.added)
        # content_type is the type argument C of this class, so the parsed model is a C.
        content = cast(C, self.content_type.model_validate(document))
        self._content = content
        MemberNode.add_members(self, content, owners)

    @property
    def content(self) -> C:
        """The content that `parse_content` parsed. Reading it before then is an error."""
        if self._content is None:
            raise RuntimeError(f"the content of {self.compute_path()} is read before it is parsed")
        return self._content

    def resolve_references(self, root: Node) -> None:
        """Resolve every reference in `content` against the tree under `root`."""
        for part in walk_content(self.content):
            if isinstance(part, Reference):
                part.resolve(root)

    def check(self, root: Node) -> None:
        """Verify the content once every reference in the tree is resolved. Raise `ValueError` for a violation."""
