"""The C call relocations (U-157): for each form of a C call, the ELF relocation that records its linkage path."""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from bedrock.elf.relocation import Relocation
from bedrock.elf.relocation.calculation import Call
from bedrock.elf.relocation.place import DataPlace, OperandPlace
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.ref import Ref

CALL = "isa/instructions/CALL"


class CallForm(StrEnum):
    # A direct call: a CALL whose relative target the relocation fills, in its 32-bit or its 16-bit form.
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
    forms: dict[CallForm, Ref[Relocation]] = Field(min_length=1)


def _calls_plt(relocation: Relocation) -> bool:
    return any(isinstance(term, Call) and term.name == "plt" for _, term in relocation.calculation.terms)


def _fills_call_target(relocation: Relocation) -> bool:
    return any(
        isinstance(place, OperandPlace)
        and place.operand == "relative_target"
        and any(reference.path == CALL for reference in place.instructions)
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
                fits = _fills_call_target(relocation)
            if not fits:
                raise LoadError(f"{calls.path}: {relocation.name} has no place for the {form} call")


CALL_RELOCATIONS = CallRelocationsKind("call_relocations", "call_relocation.yaml", CallRelocations)
