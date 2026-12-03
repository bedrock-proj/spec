"""EA forms. A form groups encodings of one shape; its kind selects the form type from the unit's family."""

from __future__ import annotations

from typing import Any, ClassVar

from bedrock.bit_fields import BitFieldsMixin
from bedrock.collection.emits_keys import EmitsKeysMixin
from bedrock.ea.address import Address
from bedrock.ea.form.field import EaField, EaRegisterField
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.statement.spelled import EaWriting, Spelled


class EaForm(Entity, BitFieldsMixin[EaField], EmitsKeysMixin):
    """title is the name a reader sees; forms that differ only in their autoupdate share it."""

    title: str
    description: str
    kind: str

    # The payload is the operand's value at its width (an immediate), not part of an address.
    YIELDS_VALUE: ClassVar[bool] = False

    def register_fields(self) -> dict[str, EaRegisterField]:
        """Each register field by its letter."""
        return {letter: field for letter, field in self.fields.labelled() if isinstance(field, EaRegisterField)}

    def memory_address(self) -> Address | None:
        """The address the form calculates; None for a form without a memory operand (an immediate, the escape)."""
        return None

    def escape_lengths(self) -> set[int]:
        """Descriptor byte counts that may follow this form (only an escape has any)."""
        return set()

    def notations(self) -> list[str]:
        """The assembler notation of each encoding, as manual Table 6-1 and 6.3 write it."""
        raise NotImplementedError

    def spelled(self, writing: EaWriting) -> list[Spelled]:
        """Each way a line writes the operand in this form, with each payload width the form has."""
        raise LoadError(f"a line of assembler source does not write the EA form {self.path} alone")

    def descriptor_length(self) -> int | None:
        """This form's own descriptor byte count (only an extended form has one)."""
        return None

    @classmethod
    def select(cls, data: Any, parent: Any, context: LoadContext, origin: str, relative: str) -> type[EaForm]:
        kinds = context.visible_members(EaForm, origin)
        kind = data.get("kind") if isinstance(data, dict) else None
        if kind not in kinds:
            unit = context.registry.get(origin)
            raise LoadError(
                f"{relative}: an EA form of {unit.name if unit else origin} has kind {', '.join(map(str, kinds))}, "
                f"not {kind!r}"
            )
        chosen: type[EaForm] = kinds[kind]
        return chosen
