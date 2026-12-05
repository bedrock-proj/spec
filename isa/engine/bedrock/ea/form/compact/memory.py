"""Compact memory and absolute addressing forms (`kind: memory`, D5, D6)."""

from __future__ import annotations

from typing import Literal, Self

from pydantic import model_validator

from bedrock.ea.address import Address
from bedrock.ea.form.compact import CompactVariant, IntegerCompactForm
from bedrock.role import Role


class MemoryForm(IntegerCompactForm[CompactVariant]):
    """Compact memory addressing form (displacement or `Role.ABSOLUTE`)."""

    kind: Literal["memory"]
    address: Address

    @model_validator(mode="after")
    def _validate_memory_address(self) -> Self:
        if self.role is not None and self.role is not Role.ABSOLUTE:
            raise ValueError(f"memory form {self.name!r} only accepts role='absolute', got {self.role.value!r}")
        self.address.bind_fields(self.register_fields())
        if self.role is Role.ABSOLUTE:
            if self.address.base is not None or self.address.index is not None:
                raise ValueError(f"absolute form {self.name!r} cannot have base or index")
            if not self.every_variant_sized():
                raise ValueError(f"absolute form {self.name!r} requires a size field in every variant")
        return self

    def memory_address(self) -> Address:
        return self.address

    def prefix(self) -> str:
        return "abs" if self.role is Role.ABSOLUTE else "disp"

    def notation(self, variant: CompactVariant, payload: str | None) -> str:
        if self.role is Role.ABSOLUTE:
            return f"[{payload}]"
        return self.address.notation(payload)
