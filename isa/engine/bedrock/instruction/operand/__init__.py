"""Instruction operands. An operand states its kind; the unit's operand family maps a place and kind to a type."""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, PlainValidator, ValidationInfo

from bedrock.errors import LoadError
from bedrock.instruction.operand.place import Place
from bedrock.loader.context import Validation, validation
from bedrock.loader.family import kind_literal
from bedrock.local_name import LocalName
from bedrock.notation import SyntaxPlace
from bedrock.register.width import WidthRule

# Looks up another operand of the same form by name.
Lookup = Callable[[str], "Operand | None"]


class Operand(BaseModel):
    """kind selects the type at a place; places lists where the type may appear."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True, arbitrary_types_allowed=True)

    name: str
    kind: str

    places: ClassVar[frozenset[Place]] = frozenset()
    # The operand defines the form's operation size (at most one per form).
    sets_size: ClassVar[bool] = False
    # The instruction adds the operand's value to its own address.
    relative: ClassVar[bool] = False

    @classmethod
    def kind_name(cls) -> str:
        return kind_literal(cls)

    @property
    def syntax_place(self) -> SyntaxPlace:
        return SyntaxPlace.LIST

    def notation(self, bits: int | None) -> str:
        """How assembler syntax writes the operand; bits is its field or payload width, None when fixed. A payload
        operand is written in angle brackets by the form; an operand that may bring a payload brackets itself (<ea>).
        """
        return self.name

    def written(self, widths: Mapping[str, int], payload: Collection[str]) -> str:
        """How assembler syntax writes the operand in a variant: widths maps each field and payload operand of the
        form to its bits; an operand in payload is written in angle brackets (<imm16s>).
        """
        text = self.notation(widths.get(self.name))
        return f"<{text}>" if self.name in payload else text

    @property
    def parts(self) -> tuple[LocalName[Operand], ...]:
        """Operands of the form written only inside this one."""
        return ()

    def bind(self, lookup: Lookup) -> None:
        """Bind the names of other operands of the form this operand refers to."""

    def field_values(self, letter: str, width: int, where: str) -> frozenset[int] | None:
        """The values an encoding field takes for this operand; None takes every value. Needs resolved references."""
        return None

    def check_field(self, letter: str, width: int, where: str) -> None:
        """A field operand's encoding field letter of width bits in one variant of its form holds the operand. Needs
        resolved references.
        """

    def payload_values(self, bits: int, where: str) -> frozenset[int] | None:
        """The values a payload of bits takes for this operand at decode; None takes every value."""
        return None

    def check_bits(self, bits: int, where: str) -> None:
        """A payload operand's width in one variant of its form. Needs resolved references."""

    def value_signed(self) -> bool | None:
        """Whether the encoded bits read as an integer are two's complement; None when they are not an integer (a
        register, a table, an EA, a size).
        """
        return None

    def named_width(self, size: int | None, where: str) -> int | WidthRule | None:
        """The bits of the value of an operand that names this one as its width, when the operation size is size bits;
        the width rule when the implementation sets it.
        """
        raise LoadError(f"{where}: {self.name} gives no width")

    def summary(self) -> str:
        """What the operand is, as an instruction entry's operand table says it."""
        return self.kind.replace("_", " ").capitalize()


def parse_operand(place: Place, value: Any, context: Validation) -> Operand:
    """The operand type the unit sees for place and kind validates the value."""
    kind = value.get("kind") if isinstance(value, dict) else None
    try:
        model: type[Operand] = context.load.member(Operand, (place, kind), context.origin, "operand place and kind")
    except LoadError as error:
        # A validator reports through ValueError, so the load names the file and the field.
        raise ValueError(str(error)) from None
    operand: Operand = model.model_validate(value, context=context)
    return operand


def operand_type(kind: str, context: Validation) -> type[Operand]:
    """The operand type of kind that the owner sees, at whatever place it takes."""
    members = context.load.visible_members(Operand, context.origin)
    found = {model for (_, name), model in members.items() if name == kind}
    if len(found) != 1:
        seen = ", ".join(sorted({name for _, name in members}))
        raise LoadError(f"operand kind {kind!r} is not one of {seen}")
    (model,) = found
    return model


def operand_at(place: Place) -> PlainValidator:
    """Validates an operand at place."""

    def parse(value: Any, info: ValidationInfo) -> Operand:
        if isinstance(value, Operand):
            return value
        context = validation(info)
        if context is None:
            raise ValueError(f"a {place} operand is chosen by kind only while loading")
        return parse_operand(place, value, context)

    return PlainValidator(parse)


def named_operands(entries: Any) -> Any:
    """A map from operand name to operand; the name moves into the operand."""
    if not isinstance(entries, dict):
        return entries
    return {name: {**body, "name": name} if isinstance(body, dict) else body for name, body in entries.items()}


def bind_name(name: LocalName[Operand], lookup: Lookup, kinds: tuple[type[Operand], ...], what: str) -> Operand:
    target = lookup(name.name)
    if not isinstance(target, kinds):
        raise ValueError(f"{name.name} is not {what}")
    name.bind(target)
    return target
