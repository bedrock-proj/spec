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

    @property
    def children(self) -> Mapping[str, Node]:
        return self.events

    def augment(self, augmentations: Sequence[ProcessorEventClassAugmentation]) -> Self:
        """This class with the events of `augmentations` after its own. A name it already has keeps its first event;
        `check_repeated_names` reports it."""
        events = dict(self.events)
        for augmentation in augmentations:
            for name, event in augmentation.events.items():
                events.setdefault(name, event)
        return replace(self, events=events, augmentations=(*self.augmentations, *augmentations))

    def check_repeated_names(self, augmentations: Sequence[ProcessorEventClassAugmentation]) -> Iterator[NodeFailure]:
        """A failure for each name an augmentation repeats, of this class or of an augmentation before it, in the
        augmentation's list file."""
        names = set(self.events)
        for augmentation in augmentations:
            for name in augmentation.events:
                if name in names:
                    yield NodeFailure(
                        augmentation.files[-1].path, "augment_repeated", f"the class already has an event {name}"
                    )
                names.add(name)

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        if self.declaration.events is not None:
            yield self.make_file(self.declaration.events)
        for augmentation in self.augmentations:
            yield from augmentation.files

    @property
    def references(self) -> Iterator[NodeReference]:
        if self.declaration.frame_type is not None:
            yield NodeReference(self.declaration.frame_type, nodes=(ProcessorEventFrameTypeNode,))

    @classmethod
    def of(cls, declaration: ProcessorEventClassDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`, with its own events."""
        events: Mapping[str, ProcessorEventNode] = (
            {}
            if declaration.events is None
            else ItemCollectionNode.build_items(declaration.events, directory, module, ProcessorEventNode.of)
        )
        return cls(name=name, directory=directory, module=module, declaration=declaration, events=events)
