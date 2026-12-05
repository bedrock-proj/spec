"""The contract of an extension's part of the assembler (`bedrock.<extension>.assembler`, D9, U-024, U-034): the
pieces of a line that a spelling gives, and the spelling classes that the base assembler reads from that module.
"""

from __future__ import annotations

import importlib
import inspect
from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar, Protocol

from bedrock.assembler.expression import Integers, Values
from bedrock.declaration.error import LoadError
from bedrock.ea.form import Form as EaForm
from bedrock.instruction.encoding import EaChoice
from bedrock.instruction.operand import Operand, Scale
from bedrock.register.width import WidthRule
from bedrock.specification import Isa


@dataclass(frozen=True)
class Token:
    """Fixed literal token required at a position on an assembler source line."""

    text: str


@dataclass(frozen=True)
class ToOperand:
    """Destination placing a hole's value into a form field or form payload."""

    name: str


@dataclass(frozen=True)
class ToEa:
    """Destination placing a hole's value into an EA field (`letter`) or EA payload (`letter=None`)."""

    owner: str
    letter: str | None = None


type Destination = ToOperand | ToEa | None


@dataclass(frozen=True, eq=False)
class Hole:
    """Variable slot in an operand pattern accepting a typed `Values` set."""

    values: Values
    owners: tuple[str, ...] = ()
    registers: Mapping[str, frozenset[str]] = field(default_factory=dict)
    distance: Integers | None = None
    into: Destination = None
    codes: Mapping[str, int] = field(default_factory=dict)
    literal: bool = False

    def axes(self) -> tuple[Values, ...]:
        """Return `(values,)` or `(values, distance)` axes for overlap comparison."""
        if not isinstance(self.values, Integers):
            return (self.values,)
        return (self.values, self.distance if self.distance is not None else Integers.known())

    def taking(self, values: Values) -> Hole:
        """Return a copy of this hole narrowed to `values`."""
        return Hole(
            values=values,
            owners=self.owners,
            registers=self.registers,
            distance=self.distance,
            into=self.into,
            codes=self.codes,
            literal=self.literal,
        )


type Part = Token | Hole


@dataclass(frozen=True)
class Writing:
    """Concrete variant encoding widths and operation size context for operand spelling."""

    bits: Mapping[str, int]
    payload: frozenset[str]
    allowed: Mapping[str, frozenset[int] | None]
    size: int | None
    operands: Mapping[str, Operand]
    where: str


@dataclass(frozen=True)
class EaWriting:
    """EA operand width and index-scale context needed to spell an `EaForm`."""

    owner: str
    width: int | WidthRule | None
    scale: Scale


@dataclass(frozen=True)
class EaEncoding:
    """Chosen EA form encoding bound to its owning EA operand name."""

    owner: str
    choice: EaChoice

    @property
    def bytes(self) -> int:
        return self.choice.bytes

    def describe(self) -> str:
        name = self.choice.written.name
        if self.choice.payload_name is not None:
            return f"{name} {self.choice.payload_name}"
        return f"{name} no displacement" if self.choice.extended is not None else name


@dataclass(frozen=True)
class Spelled:
    """One syntactic spelling alternative for an operand and any chosen EA encoding."""

    parts: tuple[Part, ...]
    ea: EaEncoding | None = None


class SpellContext(Protocol):
    """What the base assembler gives a spelling: the address width, how a line writes another operand of the form,
    and how it writes a scale.
    """

    @property
    def address_bits(self) -> int: ...

    def spell_operand(self, operand: Operand, writing: Writing) -> Sequence[Spelled]: ...

    def scale_part(self, scale: Scale, owners: tuple[str, ...]) -> Part: ...


class OperandSpelling[O: Operand](ABC):
    """How a line writes an operand of a type that an extension adds. A subclass names that type in `operand_type`."""

    operand_type: ClassVar[type[Operand]]

    @abstractmethod
    def spelled(self, operand: O, writing: Writing, host: SpellContext) -> Sequence[Spelled]:
        """Each way a line writes `operand`."""

    def parts(self, operand: O) -> tuple[Operand, ...]:
        """The other operands of the form whose values the writing of `operand` holds."""
        return ()


class EaFormSpelling[F: EaForm](ABC):
    """How a line writes an EA operand in an EA form of a type that an extension adds. A subclass names that type in
    `form_type`.
    """

    form_type: ClassVar[type[EaForm]]

    @abstractmethod
    def spelled(self, form: F, writing: EaWriting, host: SpellContext) -> Sequence[Spelled]:
        """Each way a line writes the EA operand in `form`, with the encoding of the form that each way gives."""


type Spelling = OperandSpelling[Any] | EaFormSpelling[Any]


@dataclass(frozen=True)
class ExtensionSpellings:
    """The spellings of the extensions of an ISA, by the type that each one takes."""

    operands: Mapping[type[Operand], OperandSpelling[Any]]
    ea_forms: Mapping[type[EaForm], EaFormSpelling[Any]]

    @classmethod
    def of(cls, isa: Isa) -> ExtensionSpellings:
        """The spellings that `bedrock.<extension>.assembler` defines, for each extension of `isa` whose engine has
        that module (U-034). The module defines each spelling as a concrete subclass of `OperandSpelling` or
        `EaFormSpelling`.
        """
        found: list[Spelling] = []
        for unit in isa.units.elements:
            if unit.is_base:
                continue
            source = isa.root / unit.root_dir / "engine" / "bedrock" / unit.package_name / "assembler.py"
            if not source.is_file():
                continue
            module = importlib.import_module(f"bedrock.{unit.package_name}.assembler")
            found += [
                spelling()
                for _, spelling in inspect.getmembers(module, inspect.isclass)
                if spelling.__module__ == module.__name__
                and issubclass(spelling, (OperandSpelling, EaFormSpelling))
                and not inspect.isabstract(spelling)
            ]
        return cls.taking(found)

    @classmethod
    def taking(cls, spellings: Iterable[Spelling]) -> ExtensionSpellings:
        """The spellings `spellings`; two of them may not take the same type."""
        operands: dict[type[Operand], OperandSpelling[Any]] = {}
        ea_forms: dict[type[EaForm], EaFormSpelling[Any]] = {}
        for spelling in spellings:
            kind: type[Operand] | type[EaForm]
            taken: Spelling
            if isinstance(spelling, OperandSpelling):
                kind = spelling.operand_type
                taken = operands.setdefault(kind, spelling)
            else:
                kind = spelling.form_type
                taken = ea_forms.setdefault(kind, spelling)
            if taken is not spelling:
                raise LoadError(f"{type(taken).__name__} and {type(spelling).__name__} both spell {kind.__name__}")
        return cls(operands, ea_forms)

    def operand(self, operand: Operand) -> OperandSpelling[Any] | None:
        """The spelling of the type of `operand` or of the nearest type it extends, if an extension gives one."""
        return next((self.operands[cls] for cls in type(operand).__mro__ if cls in self.operands), None)

    def ea_form(self, form: EaForm) -> EaFormSpelling[Any] | None:
        """The spelling of the type of `form` or of the nearest type it extends, if an extension gives one."""
        return next((self.ea_forms[cls] for cls in type(form).__mro__ if cls in self.ea_forms), None)

    def parts(self, operand: Operand) -> tuple[Operand, ...]:
        """The other operands of the form whose values the writing of `operand` holds."""
        spelling = self.operand(operand)
        return () if spelling is None else spelling.parts(operand)
