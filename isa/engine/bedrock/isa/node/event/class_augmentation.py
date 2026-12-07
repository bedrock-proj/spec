"""The events an extension adds to a base event class."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.event.extension_class_collection import ProcessorEventExtensionClassCollectionDeclaration
from bedrock.isa.node.event.main import ProcessorEventNode
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode


@dataclass(frozen=True, slots=True)
class ProcessorEventClassAugmentation:
    """`events`, which an extension's class directory adds to the base event class `augments` names. `files` are the
    directory's `class.yaml` and list file."""

    augments: SpecificationReferenceDeclaration
    events: Mapping[str, ProcessorEventNode]
    files: tuple[NodeFile, ...]

    @classmethod
    def of_classes(
        cls, classes: ProcessorEventExtensionClassCollectionDeclaration, directory: Path, module: Path | None
    ) -> tuple["ProcessorEventClassAugmentation", ...]:
        """The augmentation of each class directory that the list file `classes`, read at `directory`, names."""
        augmentations: list[ProcessorEventClassAugmentation] = []
        for name, directory_declaration in classes.items.items():
            place = directory / name
            events = ItemCollectionNode.build_items(directory_declaration.events, place, module, ProcessorEventNode.of)
            files = (
                NodeFile(directory_declaration.class_, place, module),
                NodeFile(directory_declaration.events, place, module),
            )
            augmentations.append(cls(directory_declaration.class_.augments, events, files))
        return tuple(augmentations)
