"""The C call relocations (U-157): for each form of a C call, the ELF relocation that records its linkage path, and the
instruction whose relative target a direct or PLT call relocation fills. The name of each form names its prose file,
<form>.tex beside the declaration, which the call relocation table shows for that form.
"""

from __future__ import annotations

from enum import StrEnum
from typing import ClassVar

from pydantic import Field

from bedrock.elf.relocation import Relocation
from bedrock.elf.relocation.calculation import Call
from bedrock.elf.relocation.place import DataPlace, OperandPlace
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.loader.registry import Registry
from bedrock.ref import Ref


class CallForm(StrEnum):
    # A direct call: the call instruction whose relative target the relocation fills, in its 32-bit or 16-bit form.
    DIRECT = "direct"
    DIRECT_SHORT = "direct_short"
    # A call through the PLT entry of the symbol, in the 32-bit or the 16-bit form.
    PLT = "plt"
    PLT_SHORT = "plt_short"
    # The large code model: the 64-bit address of the PLT entry in a data word, which the call goes through.
    PLT_ADDRESS = "plt_address"


_THROUGH_PLT = {CallForm.PLT, CallForm.PLT_SHORT, CallForm.PLT_ADDRESS}


class CallRelocations(Entity):
    description: str
    instruction: Ref[Instruction]
    forms: dict[CallForm, Ref[Relocation]] = Field(min_length=1)

    prose_fields: ClassVar[tuple[str, ...]] = ("prose", "forms")


def _calls_plt(relocation: Relocation) -> bool:
    return any(isinstance(term, Call) and term.name == "plt" for _, term in relocation.calculation.terms)


def _fills_call_target(relocation: Relocation, instruction: Instruction, registry: Registry) -> bool:
    """A place of the relocation is an operand of the instruction that the instruction adds to its own address: the
    relative target of the call.
    """
    return any(
        isinstance(place, OperandPlace)
        and place.operand.relative
        and any(path == instruction.path for path, _ in place.widths(registry))
        for place in relocation.places
    )


class CallRelocationsKind(DeclarationKind[object, CallRelocations]):
    def check(self, context: LoadContext, owner: object, calls: CallRelocations) -> None:
        for form, reference in calls.forms.items():
            relocation = reference.get()
            if (form in _THROUGH_PLT) != _calls_plt(relocation):
                where = "goes through" if form in _THROUGH_PLT else "does not go through"
                raise LoadError(f"{calls.path}: the {form} call {where} the PLT, and {relocation.name} does not match")
            if form is CallForm.PLT_ADDRESS:
                fits = any(isinstance(place, DataPlace) for place in relocation.places)
            else:
                fits = _fills_call_target(relocation, calls.instruction.get(), context.registry)
            if not fits:
                raise LoadError(f"{calls.path}: {relocation.name} has no place for the {form} call")


CALL_RELOCATIONS = CallRelocationsKind("call_relocations", "call_relocation.yaml", CallRelocations)
