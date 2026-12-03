"""How a line writes an EA operand in each EA form of its profile (Instruction Statements section). An extension
registers the EA form kinds it adds in bedrock.<extension>.statement.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache, singledispatch

from bedrock.ea.address import ADDRESS_BITS, Address, FieldRegister, FixedRegister, Update
from bedrock.ea.form import EaForm
from bedrock.ea.form.compact import Payload
from bedrock.ea.form.compact.escape import EscapeForm
from bedrock.ea.form.compact.immediate import ImmediateForm
from bedrock.ea.form.compact.memory import MemoryForm, PayloadRole
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.form.field import EaRegisterField
from bedrock.ea.profile import EaProfile
from bedrock.errors import LoadError
from bedrock.statement.line import Hole, Part, Token
from bedrock.statement.spelled import EaWriting, Same, Spelled, address, fixed_register_hole, register_hole
from bedrock.statement.value import Integers, field_integers


@lru_cache(maxsize=256)
def ways(profile: Same, excluded: frozenset[str], writing: EaWriting) -> tuple[Spelled, ...]:
    """Each EA form of the profile whose path excluded does not hold, with each payload width it has. An EXT escape
    writes nothing of its own: an extended form whose descriptor length the escape gives follows it.
    """
    found = profile.item
    assert isinstance(found, EaProfile)
    forms = [form for form in found.all_forms if form.path not in excluded]
    result: list[Spelled] = []
    for form in forms:
        if isinstance(form, EscapeForm):
            for encoding in form.encodings():
                length = encoding.variant.descriptor_bytes
                for extended in forms:
                    if isinstance(extended, ExtendedForm) and extended.descriptor_length() == length:
                        result += _after(extended, writing, encoding.payload)
        elif not isinstance(form, ExtendedForm):
            result += spelled(form, writing)
    return tuple(result)


@singledispatch
def spelled(form: EaForm, writing: EaWriting) -> list[Spelled]:
    """Each way a line writes the operand in this form, with each payload width the form has."""
    raise LoadError(f"a line of assembler source does not write the EA form {form.path} alone")


@spelled.register
def _immediate(form: ImmediateForm, writing: EaWriting) -> list[Spelled]:
    """An expression at the width of the operand's value."""
    if not isinstance(writing.width, int):
        raise LoadError(f"{writing.owner} has no fixed width for an immediate of {form.path}")
    found: list[Spelled] = []
    for encoding in form.encodings():
        payload = encoding.payload
        assert payload is not None
        values = field_integers(payload.bits, payload.signed, writing.width, None, unknown=True)
        name = f"{form.name} {form.payload_name(payload)}"
        found.append(Spelled((Hole(values, (writing.owner,)),), payload.bits // 8, name))
    return found


@spelled.register
def _memory(form: MemoryForm, writing: EaWriting) -> list[Spelled]:
    found: list[Spelled] = []
    owners = (writing.owner,)
    for encoding in form.encodings():
        payload = encoding.payload
        values = (
            None if payload is None else field_integers(payload.bits, payload.signed, ADDRESS_BITS, None, unknown=True)
        )
        if form.role is PayloadRole.ABSOLUTE:
            assert values is not None
            writings: list[tuple[Part, ...]] = [(Token("["), Hole(values, owners), Token("]"))]
        else:
            writings = _address(form.address, form.register_fields(), values, writing.scale, owners)
        name = form.name if payload is None else f"{form.name} {form.payload_name(payload)}"
        size = 0 if payload is None else payload.bits // 8
        found += [Spelled(parts, size, name) for parts in writings]
    return found


def _after(form: ExtendedForm, writing: EaWriting, displacement: Payload | None) -> list[Spelled]:
    """Each way a line writes the extended form after an escape whose displacement is displacement (None: no
    displacement).
    """
    values = (
        None
        if displacement is None
        else field_integers(displacement.bits, displacement.signed, ADDRESS_BITS, None, unknown=True)
    )
    writings = _address(form.address, form.register_fields(), values, writing.scale, (writing.owner,))
    size = form.descriptor_length() + (0 if displacement is None else displacement.bits // 8)
    name = f"{form.name} {'no displacement' if displacement is None else displacement.notation('disp')}"
    return [Spelled(parts, size, name) for parts in writings]


def _address(
    found: Address,
    fields: Mapping[str, EaRegisterField],
    displacement: Integers | None,
    scale: Integers,
    owners: tuple[str, ...],
) -> list[tuple[Part, ...]]:
    """The parts of each way a line writes the address, as its notation writes it with names and values in place of
    the register fields, the scale and the displacement.
    """
    segment = None if found.segment is None else _hole(found.segment, fields, owners)
    base = None if found.base is None else _parts(found.base, fields, owners)
    index = None if found.index is None else _parts(found.index, fields, owners)
    return address(segment, base, index, scale if index is not None else None, displacement, owners)


def _hole(letter: str, fields: Mapping[str, EaRegisterField], owners: tuple[str, ...]) -> Hole:
    field = fields[letter]
    return register_hole(field.group.get(), None, owners, field.per_value)


def _parts(
    register: FieldRegister | FixedRegister, fields: Mapping[str, EaRegisterField], owners: tuple[str, ...]
) -> tuple[Part, ...]:
    if isinstance(register, FieldRegister):
        hole = _hole(register.field, fields, owners)
    else:
        hole = fixed_register_hole(register.target.get().name, owners)
    if register.update is Update.POST_INC:
        return (hole, Token("++"))
    if register.update is Update.PRE_DEC:
        return (Token("--"), hole)
    return (hole,)
