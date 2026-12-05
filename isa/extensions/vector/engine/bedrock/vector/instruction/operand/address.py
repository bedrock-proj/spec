"""VECTOR `AddressOperand` structured fixed operand (`VGATHER`/`VSCATTER`, D5, Q8)."""

from __future__ import annotations

from collections.abc import Mapping
from collections.abc import Set as AbstractSet
from typing import Literal, Self

from pydantic import model_validator

from bedrock.declaration.error import LoadError
from bedrock.declaration.reference import LocalName
from bedrock.instruction.operand import AddressingMixin, Operand, Place, Width, WidthMixin
from bedrock.instruction.operand.register import RegisterOperand
from bedrock.vector.instruction.operand.displacement import DisplacementOperand


class AddressOperand(Operand, WidthMixin, AddressingMixin):
    """Per-element indexed/strided address composed from sibling operands in the same form."""

    kind: Literal["address"] = "address"
    place: Place = Place.FIXED
    base: LocalName[Operand] | None = None
    stride: LocalName[Operand] | None = None
    index: LocalName[Operand] | None = None
    scaled: bool = False
    displacement: LocalName[Operand] | None = None
    width: Width

    @model_validator(mode="after")
    def _validate_slots(self) -> Self:
        if self.stride is not None and (self.index is not None or self.base is None):
            raise ValueError(f"{self.name}: stride requires base and forbids index")
        if self.scaled and self.index is None:
            raise ValueError(f"{self.name}: scaled requires index")
        if self.displacement is not None and not self.scaled:
            raise ValueError(f"{self.name}: displacement requires scaled index")
        if self.base is None and self.stride is None and self.index is None:
            raise ValueError(f"{self.name}: address requires at least one of base, stride, or index")
        return self

    @property
    def parts(self) -> tuple[LocalName[Operand], ...]:
        """All operand slots referenced by this gather/scatter address."""
        return tuple(slot for slot in (self.base, self.stride, self.index, self.displacement) if slot is not None)

    def check_in_form(self, operands: Mapping[str, Operand], where: str) -> None:
        """Bind `base`/`stride`/`index` to `RegisterOperand`s and `displacement` to `DisplacementOperand`."""
        for slot in (self.base, self.stride, self.index):
            if slot is None:
                continue
            target = operands.get(slot.name)
            if not isinstance(target, RegisterOperand):
                raise LoadError(f"{where}: address slot {slot.name!r} must reference a RegisterOperand")
            slot.bind(target)
        if self.displacement is not None:
            disp = operands.get(self.displacement.name)
            if not isinstance(disp, DisplacementOperand):
                raise LoadError(
                    f"{where}: address displacement {self.displacement.name!r} must reference a DisplacementOperand"
                )
            self.displacement.bind(disp)

    def written(self, widths: Mapping[str, int], payload_names: AbstractSet[str]) -> str:
        terms: list[str] = []
        for slot in (self.base, self.stride, self.index, self.displacement):
            if slot is None:
                continue
            part = slot.target
            text = part.written(widths, payload_names)
            if slot is self.index and self.scaled:
                text += " * scale"
            terms.append(text)
        return f"[{' + '.join(terms)}]"
