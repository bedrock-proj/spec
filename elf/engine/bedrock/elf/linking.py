"""Dynamic linking: the reserved entries of the global offset table (U-161) with the relaxations of the instructions
that read a slot, and the layout of a PLT entry (U-162).
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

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


class GotRelaxation(BaseModel):
    """An instruction that reads a GOT slot, and the instruction that replaces it when the linker relaxes it. The
    replacement is as long as the original and has a payload of the same width at the same offset.
    """

    model_config = ConfigDict(extra="forbid")

    original: Statement
    relaxed: Statement

    def relax(self, registry: Registry, where: str) -> tuple[Encoded, Encoded]:
        """The encodings of the original and of the replacement. Needs resolved references."""
        if self.original.relocation is None or self.relaxed.relocation is None:
            raise LoadError(f"{where}: an instruction of a GOT relaxation has no relocation")
        original = self.original.encode(registry, where)
        relaxed = self.relaxed.encode(registry, where)
        widths = (self.original.relocation.get().bits, self.relaxed.relocation.get().bits)
        if widths[0] != widths[1]:
            raise LoadError(
                f"{where}: {self.original.assembly} has a {widths[0]}-bit field, but {self.relaxed.assembly} has a "
                f"{widths[1]}-bit field"
            )
        shapes = [
            (len(encoded.data), [payload.offset for payload in encoded.payloads]) for encoded in (original, relaxed)
        ]
        if shapes[0] != shapes[1]:
            raise LoadError(
                f"{where}: {self.original.assembly} is {shapes[0][0]} bytes with its field at {shapes[0][1]}, but "
                f"{self.relaxed.assembly} is {shapes[1][0]} bytes with its field at {shapes[1][1]}"
            )
        return original, relaxed


class GlobalOffsetTable(SlotList):
    """The reserved entries at the GOT base, and the relaxations of the instructions that read a slot."""

    relaxations: list[GotRelaxation] = Field(min_length=1)


class GotKind(DeclarationKind[object, GlobalOffsetTable]):
    def check(self, context: LoadContext, owner: object, got: GlobalOffsetTable) -> None:
        for relaxation in got.relaxations:
            relaxation.relax(context.registry, got.path)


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


GOT = GotKind("got", "got.yaml", GlobalOffsetTable)
PLT = PltKind("plt", "plt.yaml", PltEntry)
