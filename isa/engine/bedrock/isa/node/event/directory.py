"""`event/` of the base module as a node: the event classes, the frame, the error codes and the frame types."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.event.directory import ProcessorEventDirectoryDeclaration
from bedrock.isa.node.event.class_ import ProcessorEventClassNode
from bedrock.isa.node.event.error_code import ProcessorEventErrorCodeNode
from bedrock.isa.node.event.frame.main import ProcessorEventFrameNode
from bedrock.isa.node.event.frame_type import ProcessorEventFrameTypeNode
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node


@dataclass(frozen=True, slots=True, kw_only=True)
class ProcessorEventDirectoryNode(Node):
    """The event classes by name, then `frame`, `error_codes` and `frame_types`."""

    declaration: ProcessorEventDirectoryDeclaration
    classes: Mapping[str, ProcessorEventClassNode]
    frame: ProcessorEventFrameNode
    error_codes: ItemCollectionNode[ProcessorEventErrorCodeNode]
    frame_types: ItemCollectionNode[ProcessorEventFrameTypeNode]

    @property
    def children(self) -> Mapping[str, Node]:
        return {**self.classes, "frame": self.frame, "error_codes": self.error_codes, "frame_types": self.frame_types}

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        yield self.make_file(self.declaration.classes)

    @classmethod
    def of(
        cls, declaration: ProcessorEventDirectoryDeclaration, name: str, directory: Path, module: Path | None
    ) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(
            name=name,
            directory=directory,
            module=module,
            declaration=declaration,
            classes=ItemCollectionNode.build_items(declaration.classes, directory, module, ProcessorEventClassNode.of),
            frame=ProcessorEventFrameNode.of(declaration.frame, "frame", directory, module),
            error_codes=ItemCollectionNode.of(
                declaration.error_codes,
                "error_codes",
                directory / "error_codes",
                module,
                ProcessorEventErrorCodeNode.of,
            ),
            frame_types=ItemCollectionNode.of(
                declaration.frame_types,
                "frame_types",
                directory / "frame_types",
                module,
                ProcessorEventFrameTypeNode.of,
            ),
        )
