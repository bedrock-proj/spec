"""Dynamic linking: the reserved entries of the global offset table (U-161) and the layout of a PLT entry (U-162)."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import Field

from bedrock.elf.slot_list import SlotList
from bedrock.elf.statement import Statement
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.instruction.assemble import Encoded
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.loader.registry import Registry


@dataclass(frozen=True)
class PltLayout:
    """A PLT entry laid out: each statement at its offset with its encoding, then the padding."""

    statements: list[tuple[int, Statement, Encoded]]
    padding: Encoded
    padding_offset: int
    padding_count: int


class PltEntry(Entity):
    """An ordinary PLT entry: bytes long and aligned to align, its statements in order, then the padding statement
    repeated to the end.
    """

    description: str
    bytes_: int = Field(alias="bytes", gt=0)
    align: int = Field(gt=0)
    statements: list[Statement] = Field(min_length=1)
    padding: str

    def layout(self, registry: Registry) -> PltLayout:
        """Needs resolved references."""
        placed: list[tuple[int, Statement, Encoded]] = []
        offset = 0
        for statement in self.statements:
            encoded = statement.encode(registry, self.path)
            placed.append((offset, statement, encoded))
            offset += len(encoded.data)
        padding = Statement(assembly=self.padding).encode(registry, self.path)
        rest = self.bytes_ - offset
        if rest < 0 or rest % len(padding.data):
            raise LoadError(f"{self.path}: {rest} bytes after the statements are not a whole number of {self.padding}")
        return PltLayout(placed, padding, offset, rest // len(padding.data))


class PltKind(DeclarationKind[object, PltEntry]):
    def check(self, context: LoadContext, owner: object, entry: PltEntry) -> None:
        entry.layout(context.registry)


GOT = DeclarationKind("got", "got.yaml", SlotList)
PLT = PltKind("plt", "plt.yaml", PltEntry)
