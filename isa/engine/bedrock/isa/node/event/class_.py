"""`class.yaml` under `event/` as a node: an event class and its events, with those extensions add to it."""

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.event.class_ import ProcessorEventClassDeclaration
from bedrock.isa.node.event.class_augmentation import ProcessorEventClassAugmentation
from bedrock.isa.node.event.frame_type import ProcessorEventFrameTypeNode
from bedrock.isa.node.event.main import ProcessorEventNode
from bedrock.node.failure import NodeFailure
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class ProcessorEventClassNode(Node):
    """An event class: `events` are its own, then those of each augmentation in module order."""

    declaration: ProcessorEventClassDeclaration
    events: Mapping[str, ProcessorEventNode]
    augmentations: tuple[ProcessorEventClassAugmentation, ...] = ()

    def children(self) -> Mapping[str, Node]:
        return self.events

    def augmented(self, augmentations: Sequence[ProcessorEventClassAugmentation]) -> tuple[Self, list[NodeFailure]]:
        """This class with the events of `augmentations` after its own, and a failure for each name an augmentation
        repeats, in the augmentation's list file."""
        events = dict(self.events)
        failures: list[NodeFailure] = []
        for augmentation in augmentations:
            for name, event in augmentation.events.items():
                if name in events:
                    failure = NodeFailure(
                        augmentation.files[-1].path, "augment_repeated", f"the class already has an event {name}"
                    )
                    failures.append(failure)
                else:
                    events[name] = event
        node = replace(self, events=events, augmentations=(*self.augmentations, *augmentations))
        return node, failures

    def files(self) -> Iterator[NodeFile]:
        yield self.file(self.declaration)
        if self.declaration.events is not None:
            yield self.file(self.declaration.events)
        for augmentation in self.augmentations:
            yield from augmentation.files

    def references(self) -> Iterator[NodeReference]:
        if self.declaration.frame_type is not None:
            yield NodeReference(self.declaration.frame_type, nodes=(ProcessorEventFrameTypeNode,))

    @classmethod
    def of(cls, declaration: ProcessorEventClassDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`, with its own events."""
        events: Mapping[str, ProcessorEventNode] = (
            {}
            if declaration.events is None
            else ItemCollectionNode.item_nodes(declaration.events, directory, module, ProcessorEventNode.of)
        )
        return cls(name=name, directory=directory, module=module, declaration=declaration, events=events)
