"""Instructions: one mnemonic per member, each with one or more encoded forms."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, model_validator

from bedrock.collection import Collection
from bedrock.cpuid.field import CpuidField, CpuidFieldKind
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.instruction.form import Form
from bedrock.key.name import Name
from bedrock.key.pattern import Pattern
from bedrock.loader.array import expand_member
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import Kind
from bedrock.loader.listing import read_listing
from bedrock.ref import Ref
from bedrock.unit import Unit


class Privilege(StrEnum):
    UNPRIVILEGED = "unprivileged"
    SUPERVISOR = "supervisor"


class FlagEffect(StrEnum):
    """Effect on one FLAGS bit. computed means the instruction body in Sail supplies the value."""

    ZERO = "zero"
    ONE = "one"
    UNCHANGED = "unchanged"
    COMPUTED = "computed"


class Repeat(BaseModel):
    """Repeat eligibility. repcc_observes is absent when the instruction is not REPcc eligible."""

    model_config = ConfigDict(extra="forbid")

    rep: bool
    repcc_observes: str | None = None


class Flags(BaseModel):
    model_config = ConfigDict(extra="forbid")

    Z: FlagEffect
    N: FlagEffect
    C: FlagEffect
    V: FlagEffect


COMPUTED = "computed"


class Instruction(Entity):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    description: str
    privilege: Privilege
    repeat: Repeat | None = None
    flags: Flags
    forms: Collection[Pattern, Form]
    required_cpuid: list[Ref[CpuidField]] = []

    @model_validator(mode="after")
    def _check(self) -> Instruction:
        if not len(self.forms):
            raise ValueError("an instruction needs at least one form")
        if self.repeat is not None and self.repeat.repcc_observes not in (None, COMPUTED):
            for index, form in enumerate(self.forms):
                if form.operand(self.repeat.repcc_observes) is None:
                    raise ValueError(f"form {index} has no operand {self.repeat.repcc_observes} for repcc_observes")
        return self


class InstructionKind(Kind[Unit]):
    slot = "instructions"

    def load(self, context: LoadContext, unit: Unit) -> Collection[Name, Instruction] | None:
        listing = f"{unit.root}/instructions/instruction.yaml"
        if not context.exists(listing):
            return None
        members: list[Instruction] = []
        for element in read_listing(context.read(listing), listing):
            relative = f"{unit.root}/instructions/{element}/instruction.yaml"
            if not context.exists(relative):
                raise LoadError(f"{listing}: {relative} for member {element} does not exist")
            for data in expand_member(context.read(relative), relative):
                instruction = context.validate(Instruction, data, relative)
                context.registry.add(instruction, f"{unit.path}/instructions/{instruction.name}")
                members.append(instruction)
        return Collection(tuple(members), tuple(member.name for member in members))

    def check(self, context: LoadContext, unit: Unit, instructions: Collection[Name, Instruction]) -> None:
        for instruction in instructions:
            context.spaces["Mnemonic"].add(Name(instruction.name), instruction.path)
            _check_predicates(instruction.required_cpuid, instruction.path)
            for index, form in enumerate(instruction.forms):
                where = f"{instruction.path} form {index}"
                form.check_syntax(where)
                _check_predicates(form.required_cpuid, where)
                context.spaces[f"Opcode[{form.opcode_space}]"].add(form.opcode_key(where), where)


def _check_predicates(required: list[Ref[CpuidField]], where: str) -> None:
    for item in required:
        if item.get().kind is not CpuidFieldKind.PREDICATE:
            raise LoadError(f"{where}: required_cpuid {item.path} is a number, not a predicate")


KIND = InstructionKind()
