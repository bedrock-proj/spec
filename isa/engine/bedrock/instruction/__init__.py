"""Instructions: one mnemonic per member, each with one or more encoded forms."""

from __future__ import annotations

from pydantic import ConfigDict, Field, model_validator

from bedrock.collection import Collection
from bedrock.cpuid.field import CpuidField
from bedrock.entity import Entity
from bedrock.instruction.flags import Flags
from bedrock.instruction.form import Form
from bedrock.instruction.privilege import Privilege
from bedrock.instruction.repeat import ComputedResult, Repeat
from bedrock.key.slot import Slot
from bedrock.ref import Ref


class Instruction(Entity):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    description: str
    privilege: Privilege
    repeat: Repeat | None = None
    flags: Flags
    forms: Collection[Slot, Form] = Field(default_factory=lambda: Collection((), ()))
    required_cpuid: list[Ref[CpuidField]] = []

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
