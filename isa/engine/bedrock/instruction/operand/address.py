from __future__ import annotations

from typing import Literal, Self

from pydantic import model_validator

from bedrock.instruction.operand import Access, Operand, Width
from bedrock.local_name import LocalName


class AddressOperand(Operand):
    """A per-lane address built from other operands of the form (VGATHER, VSCATTER; manual 23.5.1 address forms).

    base and stride or index name register operands; scaled multiplies the index by the element width; displacement
    names a displacement payload. The operands it names appear in syntax only inside the address.
    """

    kind: Literal["address"]
    base: LocalName[Operand] | None = None
    stride: LocalName[Operand] | None = None
    index: LocalName[Operand] | None = None
    scaled: bool = False
    displacement: LocalName[Operand] | None = None
    access: Access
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
