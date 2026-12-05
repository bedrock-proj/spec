"""Extension assembler contract (`bedrock.<ext>.assembler`, D9, U-024, U-034)."""

from __future__ import annotations

import importlib
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from bedrock.assembler.expression import Integers, Names, Values
from bedrock.declaration.error import LoadError
from bedrock.ea.form import Form as EaForm
from bedrock.instruction.encoding import EaChoice
from bedrock.instruction.operand import Operand, Scale
from bedrock.register.group import RegisterGroup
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
    """Host capabilities exposed by the base assembler to base and extension spellers."""

    @property
    def address_bits(self) -> int: ...

    def spell_operand(self, operand: Operand, writing: Writing) -> Sequence[Spelled]: ...

    def register_hole(
        self,
        group: RegisterGroup,
        allowed: frozenset[int] | None,
        owners: tuple[str, ...],
        per_value: int = 1,
        into: Destination = None,
    ) -> Hole: ...

    def fixed_register_hole(self, name: str, owners: tuple[str, ...]) -> Hole: ...

    def scale_part(self, scale: Scale, owners: tuple[str, ...]) -> Part: ...


type EaFormSpeller = Callable[[Any, EaWriting, SpellContext], Sequence[Spelled]]
type OperandSpeller = Callable[[Any, Writing, SpellContext], Sequence[Spelled]]


@dataclass(frozen=True)
class AssemblerExtension:
    """Typed dispatch table exported as `ASSEMBLER` by `bedrock.<ext>.assembler`."""

    ea_forms: Mapping[type[EaForm], EaFormSpeller] = field(default_factory=dict)
    operands: Mapping[type[Operand], OperandSpeller] = field(default_factory=dict)

    @classmethod
    def merge(cls, items: Iterable[AssemblerExtension]) -> AssemblerExtension:
        """Combine multiple extension assembler fragments into one lookup table."""
        ea_forms: dict[type[EaForm], EaFormSpeller] = {}
        operands: dict[type[Operand], OperandSpeller] = {}
        for item in items:
            ea_forms.update(item.ea_forms)
            operands.update(item.operands)
        return cls(ea_forms=ea_forms, operands=operands)


def load_assembler_extensions(isa: Isa) -> AssemblerExtension:
    """Discover and merge optional `bedrock.<ext>.assembler` `ASSEMBLER` contracts (U-034)."""
    loaded: list[AssemblerExtension] = []
    for unit in isa.units.elements:
        if unit.is_base:
            continue
        engine_dir = isa.root / unit.root_dir / "engine"
        pkg_dir = engine_dir / "bedrock" / unit.package_name
        has_module = (pkg_dir / "assembler.py").is_file() or (pkg_dir / "assembler" / "__init__.py").is_file()
        if not has_module:
            continue
        engine_str = str(engine_dir)
        if engine_str not in sys.path:
            sys.path.insert(0, engine_str)
        module_name = f"bedrock.{unit.package_name}.assembler"
        module = importlib.import_module(module_name)
        contract = getattr(module, "ASSEMBLER", None)
        if not isinstance(contract, AssemblerExtension):
            raise LoadError(
                f"extension assembler module {module_name!r} must export ASSEMBLER: AssemblerExtension",
                file=str(pkg_dir / "assembler.py"),
            )
        loaded.append(contract)
    return AssemblerExtension.merge(loaded)


__all__ = [
    "AssemblerExtension",
    "Destination",
    "EaEncoding",
    "EaFormSpeller",
    "EaWriting",
    "Hole",
    "Names",
    "OperandSpeller",
    "Part",
    "SpellContext",
    "Spelled",
    "ToEa",
    "ToOperand",
    "Token",
    "Writing",
    "load_assembler_extensions",
]
