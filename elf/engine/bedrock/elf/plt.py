"""The layouts of an ordinary entry of the procedure linkage table (U-162): its statements in assembler notation, the
relocation of each, and the padding to the end of the entry. The bytes come from the ISA assembler (U-283).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, model_validator

from bedrock.assembler import Assembler, Encoded
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.declaration.tex_text import TexText
from bedrock.elf.statement import Statement
from bedrock.size import BYTE


@dataclass(frozen=True)
class PlacedPayload:
    """A payload of a statement in the entry: its offset in the entry, its byte length, its name, and the addend of its
    relocation, which is the offset of the payload in its instruction.
    """

    offset: int
    bytes: int
    name: str
    addend: int


@dataclass(frozen=True)
class PlacedStatement:
    """A statement of a form at its offset in the entry."""

    offset: int
    statement: Statement

    @property
    def opcode(self) -> bytes:
        """The bytes of the instruction before its first payload."""
        encoded = self.statement.encoded
        return encoded.data[: encoded.payloads[0].offset] if encoded.payloads else encoded.data

    @property
    def payloads(self) -> tuple[PlacedPayload, ...]:
        return tuple(
            PlacedPayload(self.offset + payload.offset, payload.bits // BYTE, payload.name, payload.offset)
            for payload in self.statement.encoded.payloads
        )


@dataclass(frozen=True)
class PltLayout:
    """A form laid out: each statement at its offset, then the padding statement repeated count times from offset."""

    statements: tuple[PlacedStatement, ...]
    padding: Encoded
    offset: int
    count: int


class PltForm(BaseModel):
    """The statements of one form of a PLT entry, by the name of the form in words."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    statements: tuple[Statement, ...] = Field(min_length=1)
    _layout: PltLayout | None = PrivateAttr(default=None)

    @property
    def layout(self) -> PltLayout:
        """The layout that the entry's check made."""
        if self._layout is None:
            raise LoadError(f"PLT form {self.name}: the form is not laid out")
        return self._layout

    def check(self, assembler: Assembler, length: int, padding: str, where: str) -> None:
        """Lay out the form: its statements fill length bytes with whole padding statements. Needs resolved
        references.
        """
        placed: list[PlacedStatement] = []
        offset = 0
        for statement in self.statements:
            statement.encode(assembler, where)
            placed.append(PlacedStatement(offset, statement))
            offset += len(statement.encoded.data)
        filler = Statement(assembly=padding)
        filler.encode(assembler, where)
        rest = length - offset
        if rest < 0 or rest % len(filler.encoded.data):
            raise LoadError(f"{where}: {rest} bytes after the statements are not a whole number of {padding}")
        self._layout = PltLayout(tuple(placed), filler.encoded, offset, rest // len(filler.encoded.data))


class PltEntry(Entity):
    """An ordinary PLT entry: bytes long and aligned to align. Each form puts its statements in order, then the padding
    statement repeated to the end.
    """

    description: TexText = Field(min_length=1)
    bytes_: int = Field(alias="bytes", gt=0)
    align: int = Field(gt=0)
    forms: tuple[PltForm, ...] = Field(min_length=1)
    padding: str = Field(min_length=1)

    @model_validator(mode="after")
    def _distinct(self) -> Self:
        names = [form.name for form in self.forms]
        if len(set(names)) != len(names):
            raise ValueError("a PLT form has one name")
        return self

    def check(self, assembler: Assembler) -> None:
        """Lay out each form. Needs resolved references."""
        for form in self.forms:
            form.check(assembler, self.bytes_, self.padding, f"{self.path}, {form.name} form")


PLT: Kind[PltEntry] = Kind(model=PltEntry, file="plt.yaml", required=True)
