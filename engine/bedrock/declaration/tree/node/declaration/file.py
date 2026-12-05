"""FileDeclarationNode: a declaration in one file, `<file_name>` itself (`isa/size.yaml`, `elf/got.yaml`)."""

from pydantic import BaseModel

from bedrock.declaration.document import read_document
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.declaration.source import Source
from bedrock.declaration.tree.placement import Placement


class FileDeclarationNode[C: BaseModel = BaseModel](DeclarationNode[C]):
    @classmethod
    def load_into(cls, placement: Placement, parent: Node) -> None:
        """Add the declaration `placement.directory/<file_name>`, named after the file."""
        file = placement.directory / cls.file_name
        if not file.is_file():
            return
        declaration = cls.find_merge_target(placement.base, file.stem) or cls(file.stem, parent, owner=placement.owner)
        declaration.sources.append(Source(file, placement.owner, read_document(file)))
