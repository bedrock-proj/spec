"""The control registers: the register of each one, its read and write, and the selector, access, reserved bits and
field values that the hand-written `write_control_register` checks (U-070, U-071, U-264). A unit's reserved bits and
field checks of a register cover the fields that the unit declares (U-089).
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.control_register import SELECTOR_BITS, Access, ControlRegister
from bedrock.sail.declaration.entity import identifier, lowercase
from bedrock.sail.layout import Bitfield, bitfield, declared_by
from bedrock.sail.register import RegisterSail
from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class ControlRegisterFunctions:
    """The functions over all control registers, each register adding a clause: opened by the base unit."""

    access_kinds: tuple[str, ...]
    selector_width: int
    width: int


@dataclass(frozen=True)
class ValueCheck:
    """A field `msb..lsb` whose value must be one of `values`."""

    msb: int
    lsb: int
    width: int
    values: tuple[int, ...]


@dataclass(frozen=True)
class ControlRegisterSail:
    register: str
    function: str
    selector: int
    selector_width: int
    access: str
    width: int
    reserved: int
    readable: int
    checks: tuple[ValueCheck, ...]


def _access_kind(access: Access) -> str:
    return f"Cr_{access.value}"


def functions(isa: Isa, unit: Unit) -> tuple[ControlRegisterFunctions, ...]:
    """The functions over all control registers, when `unit` is the base unit."""
    if not unit.is_base:
        return ()
    return (ControlRegisterFunctions(tuple(_access_kind(access) for access in Access), SELECTOR_BITS, isa.word_bits),)


def registers(isa: Isa, unit: Unit) -> tuple[tuple[RegisterSail, ControlRegister], ...]:
    """The register of each control register that `unit` declares, with its declaration."""
    return tuple(
        (RegisterSail(identifier(declared.identity), isa.word_bits, None), declared)
        for declared in isa.all_control_registers()
        if isa.unit_of(declared) is unit
    )


def _sail(isa: Isa, unit: Unit, declared: ControlRegister) -> ControlRegisterSail:
    layout = declared.effective_layout
    width = isa.word_bits
    fields = () if layout is None else declared_by(isa, unit, declared, layout)
    covered = sum(((1 << field.width) - 1) << field.bits.lsb for field in fields)
    reserved = 0 if layout is None else ((1 << width) - 1) & ~covered
    return ControlRegisterSail(
        register=identifier(declared.identity),
        function=lowercase(declared.identity),
        selector=declared.selector,
        selector_width=SELECTOR_BITS,
        access=_access_kind(declared.access),
        width=width,
        reserved=reserved,
        readable=((1 << width) - 1) & ~reserved,
        checks=tuple(
            ValueCheck(
                field.bits.msb,
                field.bits.lsb,
                field.width,
                tuple(row.value for row in field.values.target.rows),
            )
            for field in fields
            if field.values is not None
        ),
    )


def control_registers(isa: Isa, unit: Unit) -> tuple[ControlRegisterSail, ...]:
    """The read, write and checks of each control register that `unit` declares."""
    return tuple(
        _sail(isa, unit, declared) for declared in isa.all_control_registers() if isa.unit_of(declared) is unit
    )


def bitfields(isa: Isa, unit: Unit) -> tuple[Bitfield, ...]:
    """The bitfield `cr_<register>_bits` of each control register's own layout, with the fields `unit` declares."""
    return tuple(
        found
        for declared in isa.all_control_registers()
        for found in bitfield(isa, unit, declared, f"cr_{declared.identity}_bits", declared.layout)
    )
