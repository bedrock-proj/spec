"""The parameter that an instruction's Sail function takes for an operand. The module of each operand kind sits at
the relative path of the kind's model module, under `bedrock.sail` or under `bedrock.<extension>.sail` for a kind
that an extension adds; a kind without a module of its own takes the module of the nearest kind it extends. An
operand of no other kind is a value of the bits that hold it.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, ClassVar, Protocol

from bedrock.instruction.operand import Operand
from bedrock.specification import Isa
from bedrock.template import consumer_class


class Parameter(Protocol):
    """A parameter; the template of the module that defines its type writes its Sail type with the macro `type`."""

    @property
    def name(self) -> str: ...


@dataclass(frozen=True)
class BitsParameter:
    name: str
    bits: int


class OperandKind[O: Operand](ABC):
    """The Sail part of one operand kind. Each subclass names the model type it takes."""

    operand_type: ClassVar[type[Operand]]

    @abstractmethod
    def parameter(self, isa: Isa, operand: O, name: str, bits: int | None) -> Parameter:
        """The parameter `name` for `operand`, which `bits` bits of the encoding hold (None for none)."""


class _ValueKind(OperandKind[Operand]):
    operand_type = Operand

    def parameter(self, isa: Isa, operand: Operand, name: str, bits: int | None) -> Parameter:
        return BitsParameter(name, isa.word_bits if bits is None else bits)


def kind(operand: Operand) -> OperandKind[Any]:
    """The Sail part of the kind of `operand`: the `OperandKind` subclass that the module of its type, or of the
    nearest type it extends, defines for that type.
    """
    found = consumer_class(type(operand), "sail", OperandKind, lambda kind: kind.operand_type)
    if found is None or not issubclass(found, OperandKind):
        raise AssertionError(f"{type(operand).__name__} is not an operand")
    return found()
