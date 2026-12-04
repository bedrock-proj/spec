"""Instructions: one mnemonic per member, each with one or more encoded forms."""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import ConfigDict, Field, model_validator

from bedrock.attachment import Attached, Attachment, AttachmentOwnerMixin
from bedrock.collection import Collection
from bedrock.cpuid.field import CpuidField
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.instruction.alias import MnemonicAlias
from bedrock.instruction.flags import ConditionRead, Flags
from bedrock.instruction.form import Form
from bedrock.instruction.operand import Operand, named_operands, operand_at
from bedrock.instruction.operand.place import Place
from bedrock.instruction.operand.table import TableOperand
from bedrock.instruction.privilege import Privilege
from bedrock.instruction.repeat import ComputedResult, Repeat
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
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
    aliases: list[MnemonicAlias] = []
    repeat: Repeat | None = None
    flags: Flags
    implicit: Collection[Name[CollectionScope], Annotated[Operand, operand_at(Place.IMPLICIT)]] = Field(
        default_factory=lambda: Collection((), ())
    )
    forms: Collection[Slot, Form] = Field(default_factory=lambda: Collection((), ()))
    # The role in this instruction of each operand of its forms, by name; an operand that sets the size has none.
    operands: dict[str, Annotated[str, Field(min_length=1)]] = {}
    required_cpuid: list[Ref[CpuidField]] = []
    operand_tables: list[Attached[OperandTable[Any]]] = []

    @property
    def tables(self) -> list[OperandTable[Any]]:
        """The operand tables, once the load has read them."""
        return [table.get() for table in self.operand_tables]

    def selects(self, table: object) -> bool:
        """An operand of a form selects a value of table. Needs resolved references."""
        return any(
            isinstance(operand, TableOperand) and operand.table.get() is table
            for form in self.forms
            for operand in form.operands()
        )

    def attachments(self) -> list[Attachment]:
        return [Attachment(table.file, OperandTable, table.bind) for table in self.operand_tables]

    def attached(self) -> list[Any]:
        return self.tables

    @model_validator(mode="before")
    @classmethod
    def _implicit_names(cls, data: Any) -> Any:
        if isinstance(data, dict) and "implicit" in data:
            data = {**data, "implicit": named_operands(data["implicit"])}
        return data

    def implicit_operands(self, form: Form) -> list[Operand]:
        """The state the form uses without a place in syntax or encoding: the mnemonic's, then the form's own."""
        return [*self.implicit, *form.implicit]

    def spellings(self, form: Form, where: str) -> dict[str, dict[str, int]]:
        """The mnemonic as written for form: the name with its mnemonic operand's name replaced by each name of a
        value the operand allows (SETcc → SETEQ, SETZ, …), then each alias. Each spelling gives the value it selects
        for the mnemonic operand, by the operand's name. Needs resolved references.
        """
        operand = form.mnemonic_operand(where)
        if operand is None:
            return {self.name: {}}
        values = operand.table.get().values
        found = {
            self.name.replace(operand.name, name): {operand.name: values[name]} for name in operand.allowed_names(where)
        }
        return found | {alias.name: {operand.name: values[alias.value]} for alias in self.aliases}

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
        for alias in self.aliases:
            if operand is None:
                raise LoadError(f"{where}: alias {alias.name} needs an operand written into the mnemonic")
            names = operand.allowed_names(where)
            if alias.value not in names:
                raise LoadError(f"{where}: alias {alias.name} names {alias.value}, which {operand.name} does not allow")
            if alias.name in [self.name.replace(placeholder, name) for name in names]:
                raise LoadError(f"{where}: alias {alias.name} is already a spelling of {self.name}")

    @model_validator(mode="after")
    def _check(self) -> Instruction:
        if not len(self.forms):
            raise ValueError("an instruction needs at least one form")
        for index, form in enumerate(self.forms):
            if form.operand(ComputedResult.WRITTEN) is not None:
                raise ValueError(
                    f"form {index}: {ComputedResult.WRITTEN} is not an operand name; repcc_observes uses it"
                )
        self._check_roles()
        for index, form in enumerate(self.forms):
            own = {operand.name for operand in form.operands()} | {operand.name for operand in form.implicit}
            if clash := sorted(own & {operand.name for operand in self.implicit}):
                raise ValueError(f"form {index} names operands {clash} the instruction declares as implicit")
            for implicit in self.implicit:
                implicit.bind(form.operand)
        read = self.flags.read
        if isinstance(read, ConditionRead):
            for index, form in enumerate(self.forms):
                operand = form.operand(read.condition.name)
                if operand is None:
                    raise ValueError(f"form {index} has no operand {read.condition.name} for flags read")
                if index == 0:
                    read.condition.bind(operand)
        observed = self.repeat.repcc_observes if self.repeat is not None else None
        if observed is not None and not isinstance(observed, ComputedResult):
            for index, form in enumerate(self.forms):
                operand = form.operand(observed.name)
                if operand is None:
                    raise ValueError(f"form {index} has no operand {observed.name} for repcc_observes")
                if index == 0:
                    observed.bind(operand)
        return self

    def _check_roles(self) -> None:
        """Each operand of the forms has a role in operands, except an operand that sets the size."""
        shown = {operand.name: operand for form in self.forms for operand in form.operands()}
        for name in self.operands:
            if name not in shown:
                raise ValueError(f"operands gives a role to {name}, which no form has")
            if shown[name].sets_size:
                raise ValueError(f"operands gives a role to {name}, which sets the size; its kind is its role")
        missing = sorted(name for name, operand in shown.items() if not operand.sets_size and name not in self.operands)
        if missing:
            raise ValueError(f"operands gives no role to {', '.join(missing)}")

    def role(self, operand: Operand) -> str | None:
        """The role of a form's operand in this instruction, as its Field table row says it after the kind."""
        return self.operands.get(operand.name)
