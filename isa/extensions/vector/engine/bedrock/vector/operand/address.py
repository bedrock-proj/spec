from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import ClassVar, Literal, Self

from pydantic import model_validator

from bedrock.instruction.operand import Lookup, Operand, bind_name
from bedrock.instruction.operand.group.register import RegisterOperand
from bedrock.instruction.operand.mixin.addressing import AddressingMixin
from bedrock.instruction.operand.mixin.width import Width, WidthMixin
from bedrock.instruction.operand.place import Place
from bedrock.local_name import LocalName
from bedrock.vector.operand.displacement import DisplacementOperand


class AddressOperand(AddressingMixin, WidthMixin, Operand):
    """A per-element address built from other operands of the form (VGATHER, VSCATTER; manual 23.5.1 address forms).

    base and stride or index name register operands; scaled multiplies the index by the element width; displacement
    names a displacement payload. The operands it names appear in syntax only inside the address.
    """

    places: ClassVar = frozenset({Place.FIXED})

    kind: Literal["address"]
    base: LocalName[Operand] | None = None
    stride: LocalName[Operand] | None = None
    index: LocalName[Operand] | None = None
    scaled: bool = False
    displacement: LocalName[Operand] | None = None
    width: Width

    @model_validator(mode="after")
    def _slots(self) -> Self:
        if self.stride is not None and (self.index is not None or self.base is None):
            raise ValueError(f"{self.name}: a stride goes with a base and no index")
        if self.scaled and self.index is None:
            raise ValueError(f"{self.name}: scaled needs an index")
        if self.displacement is not None and not self.scaled:
            raise ValueError(f"{self.name}: a displacement follows a scaled index")
        if self.base is None and self.stride is None and self.index is None:
            raise ValueError(f"{self.name}: an address needs a base, stride or index")
        return self

    @property
    def parts(self) -> tuple[LocalName[Operand], ...]:
        return tuple(part for part in (self.base, self.stride, self.index, self.displacement) if part is not None)

    def bind(self, lookup: Lookup) -> None:
        super().bind(lookup)
        for slot in (self.base, self.stride, self.index):
            if slot is not None:
                bind_name(slot, lookup, (RegisterOperand,), f"a register operand (part of {self.name})")
        if self.displacement is not None:
            bind_name(self.displacement, lookup, (DisplacementOperand,), f"a displacement (part of {self.name})")

    def written(self, widths: Mapping[str, int], payload: Collection[str]) -> str:
        """The address as [base + stride], [base + index * scale + displacement] or [index], each part written as its
        operand writes it.
        """
        terms = [part.get().written(widths, payload) for part in (self.base, self.stride) if part is not None]
        if self.index is not None:
            index = self.index.get().written(widths, payload)
            terms.append(f"{index} * scale" if self.scaled else index)
        if self.displacement is not None:
            terms.append(self.displacement.get().written(widths, payload))
        return f"[{' + '.join(terms)}]"

    def summary(self) -> str:
        return "Per-element address"
