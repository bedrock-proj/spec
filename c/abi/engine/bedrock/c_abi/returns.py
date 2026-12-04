"""The C return register rules (U-155): for each kind of result, where a callee leaves it."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from bedrock.bits import BYTE
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.loader.registry import Registry
from bedrock.ref import Ref
from bedrock.register import Register
from bedrock.register.group import RegisterGroup


class InRegisters(BaseModel):
    """The result in these registers, the low word in the first."""

    model_config = ConfigDict(extra="forbid")

    registers: list[Ref[Register]] = Field(min_length=1, max_length=2)

    def held(self) -> list[Ref[Register]]:
        return self.registers


class Components(BaseModel):
    """A complex result: its real component in one register and its imaginary component in the next."""

    model_config = ConfigDict(extra="forbid")

    real: Ref[Register]
    imaginary: Ref[Register]

    def held(self) -> list[Ref[Register]]:
        return [self.real, self.imaginary]


class ObjectBytes(BaseModel):
    """An object of at most max_bytes: its bytes in increasing address order through the registers in turn. max_bytes
    is the bytes of the registers together.
    """

    model_config = ConfigDict(extra="forbid")

    registers: list[Ref[Register]] = Field(min_length=1)
    max_bytes: int = Field(gt=0)

    def held(self) -> list[Ref[Register]]:
        return self.registers


class Indirect(BaseModel):
    """The result in a caller-allocated sret buffer, whose address is in the sret address register of the table."""

    model_config = ConfigDict(extra="forbid")

    sret: Literal[True]

    def held(self) -> list[Ref[Register]]:
        return []


type ReturnRule = InRegisters | Components | ObjectBytes | Indirect


class Returns(Entity):
    """Each kind of result by its name, in the order of the document's table, and the register that holds the address
    of an sret buffer: the caller passes the address in it, and the callee returns the same address in it.
    """

    description: str
    sret_address: Ref[Register]
    kinds: dict[str, ReturnRule] = Field(min_length=1)


def _consecutive(registers: list[Register], registry: Registry) -> bool:
    """The registers are of one group and follow each other in its order."""
    group = registry.parent(registers[0], RegisterGroup)
    members = list(group.members)
    if any(register not in members for register in registers):
        return False
    start = members.index(registers[0])
    return members[start : start + len(registers)] == registers


def _check_bytes(returns: Returns, kind: str, rule: ObjectBytes, registers: list[Register], registry: Registry) -> None:
    group = registry.parent(registers[0], RegisterGroup)
    bits = group.bits
    if bits is None:
        raise LoadError(f"{returns.path}: {kind!r} holds object bytes in {group.path}, whose width is a width rule")
    if rule.max_bytes != bits // BYTE * len(registers):
        raise LoadError(
            f"{returns.path}: {kind!r} holds {rule.max_bytes} bytes in {len(registers)} registers of {bits} bits"
        )


class ReturnsKind(DeclarationKind[object, Returns]):
    def check(self, context: LoadContext, owner: object, returns: Returns) -> None:
        for kind, rule in returns.kinds.items():
            registers = [reference.get() for reference in rule.held()]
            if len(registers) > 1 and not _consecutive(registers, context.registry):
                held = ", ".join(register.path for register in registers)
                raise LoadError(f"{returns.path}: {kind!r} holds {held}, which do not follow each other in one group")
            if isinstance(rule, ObjectBytes):
                _check_bytes(returns, kind, rule, registers, context.registry)


RETURNS = ReturnsKind("returns", "return.yaml", Returns)
