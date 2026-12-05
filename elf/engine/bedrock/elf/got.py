"""The global offset table (U-161): its reserved entries, and the relaxations of the instructions that read a slot."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from bedrock.assembler import Assembler
from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.elf.record import WordRecord
from bedrock.elf.relocation import Relocation
from bedrock.elf.statement import Statement


class GotRelaxation(BaseModel):
    """An instruction that reads a GOT slot, and the instruction that replaces it when the linker relaxes it. The
    replacement is as long as the original and has a payload of the same width at the same offset.
    """

    model_config = ConfigDict(extra="forbid")

    original: Statement
    relaxed: Statement

    @property
    def original_relocation(self) -> Relocation:
        assert self.original.relocation is not None, "check gives the original its relocation"
        return self.original.relocation.target

    @property
    def relaxed_relocation(self) -> Relocation:
        assert self.relaxed.relocation is not None, "check gives the replacement its relocation"
        return self.relaxed.relocation.target

    @property
    def length(self) -> int:
        """The byte length of the original, which the replacement keeps."""
        return len(self.original.encoded.data)

    def check(self, assembler: Assembler, where: str) -> None:
        """Encode both instructions. Each has a relocation, and both have one payload of the same width at the same
        offset in the same length. Needs resolved references.
        """
        if self.original.relocation is None or self.relaxed.relocation is None:
            raise LoadError(f"{where}: an instruction of a GOT relaxation has no relocation")
        original = self.original.encode(assembler, where)
        relaxed = self.relaxed.encode(assembler, where)
        widths = (self.original_relocation.bits, self.relaxed_relocation.bits)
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


class GlobalOffsetTable(WordRecord):
    """The reserved entries at the GOT base, and the relaxations of the instructions that read a slot."""

    relaxations: tuple[GotRelaxation, ...] = Field(min_length=1)

    def check(self, assembler: Assembler) -> None:
        """Encode and check each relaxation. Needs resolved references."""
        for relaxation in self.relaxations:
            relaxation.check(assembler, str(self.path))


GOT: Kind[GlobalOffsetTable] = Kind(model=GlobalOffsetTable, file="got.yaml", required=True)
