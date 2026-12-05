"""How the relocation types of the ABI are named (elf/relocations/naming.yaml, Q13): the prefix of each name. The
notation of a relocation is the rest of its name in lowercase (elf-abi/relocations).
"""

from __future__ import annotations

from pydantic import Field

from bedrock.declaration.entity import Entity
from bedrock.declaration.kind import Kind


class RelocationNaming(Entity):
    """The prefix that each relocation name starts with."""

    prefix: str = Field(min_length=1)

    def notation(self, name: str) -> str:
        """The notation that the relocation of name has, when it has one."""
        return name.removeprefix(self.prefix).lower()


RELOCATION_NAMING: Kind[RelocationNaming] = Kind(model=RelocationNaming, file="relocations/naming.yaml", required=True)
