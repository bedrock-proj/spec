"""Opcode spaces (manual Table 5-2): the framing before a form's encoding, its length and its class selector."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from bedrock.bits import BitPattern, BitPatternField
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.value_set import ValueRange


class Selector(BaseModel):
    """The first bits after the framing select the class; they must take one of values."""

    model_config = ConfigDict(extra="forbid")

    bits: int = Field(gt=0)
    values: list[ValueRange] = Field(min_length=1)


class OpcodeSpace(Entity):
    """custom marks a space reserved for custom extensions (manual 5.2): the standard ISA assigns no encoding in it."""

    named_by_key = True

    description: str
    framing: BitPatternField
    bits: int = Field(gt=0)
    selector: Selector | None = None
    custom: bool = False

    def check(self, encoding: BitPattern, where: str) -> None:
        """The bits after the framing have the space's length and select only the space's class values."""
        if self.custom:
            raise LoadError(
                f"{where}: {self.name} is reserved for custom extensions; the standard ISA assigns no encoding"
            )
        if encoding.width != self.bits:
            raise LoadError(
                f"{where}: a {self.name} encoding has {self.bits} bits after the framing ({self.framing.text}), "
                f"not {encoding.width}"
            )
        if self.selector is not None:
            msb = encoding.width - 1
            values = encoding.values_in(msb, msb - self.selector.bits + 1)
            allowed = {value for item in self.selector.values for value in range(item.start, item.end + 1)}
            outside = sorted(values - allowed)
            if outside:
                raise LoadError(f"{where}: encoding can select class values outside {self.name}: {outside}")
