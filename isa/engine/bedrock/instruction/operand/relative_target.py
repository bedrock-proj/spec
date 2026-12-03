from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar, Literal

from bedrock.ea.address import ADDRESS_BITS
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.statement.line import Hole, ToOperand
from bedrock.statement.spelled import Spelled, Writing
from bedrock.statement.value import Integers, Unknown, field_integers, integer_name
from bedrock.value_constraint import ValueConstraintMixin


class RelativeTargetOperand(ValueConstraintMixin, Operand):
    """A signed branch displacement from the instruction's PC."""

    places: ClassVar = frozenset({Place.FIELD, Place.PAYLOAD})

    kind: Literal["relative_target"]

    def value_signed(self) -> bool:
        return True

    def notation(self, bits: int | None) -> str:
        assert bits is not None, "a relative target is a field or a payload"
        return integer_name("imm", bits, self.value_signed())

    def spelled(self, writing: Writing) -> Sequence[Spelled]:
        """The target address, any value; the place encodes the distance from the instruction address, at width 64. A
        payload takes a target the assembler does not know, as a distance.
        """
        bits = writing.bits[self.name]
        target = Integers(Integers.known().intervals, frozenset({Unknown(bits, relative=True)}))
        distance = field_integers(
            bits, self.value_signed(), ADDRESS_BITS, writing.allowed.get(self.name), unknown=False
        )
        if self.name not in writing.payload:
            target = Integers.known()
        return [Spelled((Hole(target, (self.name,), distance=distance, into=ToOperand(self.name)),))]

    def summary(self) -> str:
        return "Signed displacement from the instruction address"
