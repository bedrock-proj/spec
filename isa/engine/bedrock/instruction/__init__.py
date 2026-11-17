"""Instructions: one mnemonic per member, each with one or more encoded forms."""

from __future__ import annotations

from typing import Any

from pydantic import ConfigDict, Field, PrivateAttr, model_validator

from bedrock.attachment import AttachedFile, Attachment, AttachmentOwnerMixin
from bedrock.collection import Collection
from bedrock.cpuid.field import CpuidField
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.instruction.flags import Flags
from bedrock.instruction.form import Form
from bedrock.instruction.privilege import Privilege
from bedrock.instruction.repeat import ComputedResult, Repeat
from bedrock.key.slot import Slot
from bedrock.operand_table import OperandTable
from bedrock.ref import Ref


class Instruction(Entity, AttachmentOwnerMixin):
    """One mnemonic. title is its name in words, which the page header shows beside the mnemonic. operand_tables
    names the tables beside instruction.yaml that only its operands select from (FMOVCR's constants); each file's
    kind picks its table type.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    title: str = Field(min_length=1)
    description: str
    privilege: Privilege
    repeat: Repeat | None = None
    flags: Flags
    forms: Collection[Slot, Form] = Field(default_factory=lambda: Collection((), ()))
    required_cpuid: list[Ref[CpuidField]] = []
    operand_tables: list[AttachedFile] = []

    _tables: list[OperandTable[Any]] = PrivateAttr(default_factory=list)

    @property
    def tables(self) -> list[OperandTable[Any]]:
        return list(self._tables)

    def attachments(self) -> list[Attachment]:
        return [Attachment(file, OperandTable, self._tables.append) for file in self.operand_tables]

    def spellings(self, form: Form, where: str) -> list[str]:
        """The mnemonic as written for form: the name with its mnemonic operand's name replaced by each name of a
        value the operand allows (SETcc → SETEQ, SETZ, …). Needs resolved references.
        """
        operand = form.mnemonic_operand(where)
        if operand is None:
            return [self.name]
        return [self.name.replace(operand.name, name) for name in operand.allowed_names(where)]

    def check_mnemonic(self, form: Form, where: str) -> None:
        """The lowercase part of the name is exactly the name of the form's mnemonic operand, written once."""
        operand = form.mnemonic_operand(where)
        placeholder = operand.name if operand is not None else ""
        rest = self.name.replace(placeholder, "", 1) if placeholder else self.name
        if (placeholder and self.name.count(placeholder) != 1) or rest != rest.upper():
            raise LoadError(
                f"{where}: the lowercase part of {self.name} is the name of the operand written into the mnemonic"
                f" ({placeholder or 'the form has none'})"
            )

    @model_validator(mode="after")
    def _check(self) -> Instruction:
        if not len(self.forms):
            raise ValueError("an instruction needs at least one form")
        for index, form in enumerate(self.forms):
            if form.operand(ComputedResult.WRITTEN) is not None:
                raise ValueError(
                    f"form {index}: {ComputedResult.WRITTEN} is not an operand name; repcc_observes uses it"
                )
        observed = self.repeat.repcc_observes if self.repeat is not None else None
        if observed is not None and not isinstance(observed, ComputedResult):
            for index, form in enumerate(self.forms):
                operand = form.operand(observed.name)
                if operand is None:
                    raise ValueError(f"form {index} has no operand {observed.name} for repcc_observes")
                if index == 0:
                    observed.bind(operand)
        return self
