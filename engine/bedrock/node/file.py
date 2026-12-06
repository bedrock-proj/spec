"""A declaration file that a node of the specification tree holds."""

from dataclasses import dataclass
from pathlib import Path

from bedrock.declaration.directory import DirectoryDeclaration


@dataclass(frozen=True, slots=True)
class NodeFile:
    """`declaration`, read at `directory`, of the module `module`: the directory of the extension it belongs to, or
    `None` for the base module and the ABIs."""

    declaration: DirectoryDeclaration
    directory: Path
    module: Path | None

    @property
    def path(self) -> Path:
        """The file itself, or its directory for a declaration made of children only."""
        file = self.declaration.FILE
        return self.directory if file is None else self.directory / file
