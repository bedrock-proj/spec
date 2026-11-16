"""The instruction kind: instructions/instruction.yaml lists the member directories."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.cpuid.field import CpuidField, CpuidFieldKind
from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.key.name import Name
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind
from bedrock.ref import Ref
from bedrock.register import Register, RegisterRole
from bedrock.unit import Unit
from bedrock.unit.scope import Mnemonic


class InstructionKind(CollectionKind[Unit, Instruction]):
    def check(self, context: LoadContext, unit: Unit, instructions: Collection[Any, Instruction]) -> None:
        flags = _flags_fields(context)
        for instruction in instructions:
            if sorted(instruction.flags) != sorted(flags):
                raise LoadError(
                    f"{instruction.path}: flags names {sorted(instruction.flags)}, not FLAGS fields {sorted(flags)}"
                )
            _check_predicates(instruction.required_cpuid, instruction.path)
            for index, form in enumerate(instruction.forms):
                where = f"{instruction.path} form {index}"
                form.check(where)
                _check_predicates(form.required_cpuid, where)


def _flags_fields(context: LoadContext) -> list[str]:
    """The field names of the one register whose role is flags."""
    found = [
        entity for entity in context.registry if isinstance(entity, Register) and entity.role is RegisterRole.FLAGS
    ]
    if len(found) != 1:
        raise LoadError(f"one register has role flags, not {[entity.path for entity in found]}")
    return [field.name for field in found[0].bit_layout.fields]


def _check_predicates(required: list[Ref[CpuidField]], where: str) -> None:
    for item in required:
        if item.get().kind is not CpuidFieldKind.PREDICATE:
            raise LoadError(f"{where}: required_cpuid {item.path} is a number, not a predicate")


INSTRUCTIONS = InstructionKind(
    "instructions",
    DirectoryLayout("instructions", "instruction", "instruction"),
    Collection[Name[Mnemonic], Instruction],
)
