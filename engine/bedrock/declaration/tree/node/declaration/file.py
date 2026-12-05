"""FileDeclarationNode: a declaration in one file, `<file_name>` itself (`isa/size.yaml`, `elf/got.yaml`)."""

import pathlib

from pydantic import BaseModel

from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.declaration import DeclarationNode


class FileDeclarationNode[C: BaseModel = BaseModel](DeclarationNode[C]):
    @classmethod
    def load_into(cls, directory: pathlib.Path, parent: Node, base: Node | None) -> None:
        """Add the declaration `directory/<file_name>`, named after the file."""
        file = directory / cls.file_name
        if not file.is_file():
            return
        declaration = cls.find_merge_target(base, file.stem) or cls(file.stem, parent)
        declaration.sources.append(file)
