"""`plt.yaml` as a node: the procedure linkage table forms."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.elf.declaration.plt import PltDeclaration
from bedrock.elf.declaration.properties import ProgramPropertyBitDeclaration
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class PltNode(Node):
    """The PLT forms: a form's selector is a bit of a program property."""

    declaration: PltDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        for form in self.declaration.forms:
            if form.selector is not None:
                yield NodeReference(form.selector, members=(ProgramPropertyBitDeclaration,))

    @classmethod
    def of(cls, declaration: PltDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
