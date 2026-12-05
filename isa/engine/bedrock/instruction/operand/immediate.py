"""Immediate integer, enumeration, or bitmap operand."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import model_validator

from bedrock.declaration.error import LoadError
from bedrock.declaration.value_set import ValueSet, constrain_values
from bedrock.instruction.operand import Operand, OperandConstraint, WidthMixin, value_set_constraint


class ImmediateValueKind(StrEnum):
    """Semantic interpretation of an immediate operand's bits."""

    INTEGER = "integer"
    ENUMERATION = "enumeration"
    BITMAP = "bitmap"


class ImmediateOperand(Operand, WidthMixin):
    """Encoded or payload immediate value operand."""

    kind: Literal["immediate"] = "immediate"
    signed: bool
    value: ImmediateValueKind = ImmediateValueKind.INTEGER
    allowed: ValueSet | None = None
    excluded: ValueSet | None = None

    @model_validator(mode="after")
    def _exclusive_constraints(self) -> Self:
        if self.allowed is not None and self.excluded is not None:
            raise ValueError(f"immediate operand {self.name!r} cannot specify both allowed and excluded")
        return self

    def _check_constraints(self, bits: int, where: str) -> frozenset[int] | None:
        if bits <= 0:
            raise LoadError(f"{where}: immediate bit width must be positive, got {bits}")
        if self.allowed is None and self.excluded is None:
            return None
        values = constrain_values(None, bits, allowed=self.allowed, excluded=self.excluded, what=where)
        if values is not None and not self.signed:
            limit = 1 << bits
            bad = sorted(v for v in values if v < 0 or v >= limit)
            if bad:
                raise LoadError(f"{where}: unsigned values {bad} exceed {bits}-bit range")
        return values

    def allowed_encodings(self, encoding_bits: int, where: str) -> frozenset[int] | None:
        return self._check_constraints(encoding_bits, where)

    def check_encoding_width(self, encoding_bits: int, where: str) -> None:
        self._check_constraints(encoding_bits, where)

    def check_payload_bits(self, bits: int, where: str) -> None:
        self._check_constraints(bits, where)

    def value_signed(self) -> bool:
        return self.signed

    def payload_notation(self, bits: int) -> str:
        if self.value is not ImmediateValueKind.INTEGER:
            return self.name
        return f"imm{bits}{'s' if self.signed else ''}"

    def constraint_data(self) -> OperandConstraint | None:
        return value_set_constraint(self.name, self.allowed, self.excluded)
