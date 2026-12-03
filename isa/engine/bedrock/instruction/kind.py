"""The instruction kind: instructions/instruction.yaml lists the member directories."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.cpuid.field import CpuidField, CpuidFieldKind
from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.flags import ConditionRead, FlagEffect
from bedrock.instruction.form import Form
from bedrock.instruction.operand.fixed_register import FixedRegisterOperand
from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.implicit_register import ImplicitRegisterOperand
from bedrock.instruction.operand.stack import StackOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.key.name import Name
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind
from bedrock.loader.registry import Registry
from bedrock.operand_table.condition_code import ConditionCodeTable
from bedrock.ref import Ref
from bedrock.register import Register, RegisterRole
from bedrock.unit import Unit
from bedrock.unit.scope import Mnemonic


class InstructionKind(CollectionKind[Unit, Instruction]):
    def check(self, context: LoadContext, unit: Unit, instructions: Collection[Any, Instruction]) -> None:
        flags = _flags_fields(context)
        attached = {
            id(table): owner for owner in context.registry if isinstance(owner, Instruction) for table in owner.tables
        }
        availability = {
            entity.availability.path
            for entity in context.registry
            if isinstance(entity, Unit) and entity.availability is not None
        }
        for instruction in instructions:
            _check_flags(instruction, flags)
            _check_predicates(instruction.required_cpuid, availability, instruction.path)
            for index, form in enumerate(instruction.forms):
                where = f"{instruction.path} form {index}"
                form.check(where)
                instruction.check_mnemonic(form, where)
                for operand in form.operands():
                    if isinstance(operand, GroupOperand):
                        operand.check_syntax(where)
                _check_own_tables(instruction, form, attached, where)
                _check_implicit(instruction, form, where)
                _check_predicates(form.required_cpuid, availability, where)
                form.require(form_requirements(context.registry, instruction, form))


def _flags_fields(context: LoadContext) -> list[str]:
    """The field names of the one register whose role is flags."""
    found = [
        entity for entity in context.registry if isinstance(entity, Register) and entity.role is RegisterRole.FLAGS
    ]
    if len(found) != 1:
        raise LoadError(f"one register has role flags, not {[entity.path for entity in found]}")
    return [field.name for field in found[0].bit_layout.fields]


def _check_flags(instruction: Instruction, fields: list[str]) -> None:
    """write gives every FLAGS field an effect, all changed or all unchanged; rules has a line for each computed field
    and no other; source is there when a field is copied and only then; read names FLAGS fields or a condition operand
    of every form.
    """
    write = instruction.flags.write
    if sorted(write) != sorted(fields):
        raise LoadError(f"{instruction.path}: flags write names {sorted(write)}, not FLAGS fields {sorted(fields)}")
    unchanged = [flag for flag, effect in write.items() if effect == FlagEffect.UNCHANGED]
    if unchanged and len(unchanged) < len(write):
        raise LoadError(
            f"{instruction.path}: writes some flags and leaves {unchanged} unchanged; an instruction writes "
            "all of FLAGS or none of it"
        )
    computed = sorted(flag for flag, effect in write.items() if effect == FlagEffect.COMPUTED)
    if sorted(instruction.flags.rules) != computed:
        raise LoadError(
            f"{instruction.path}: flags rules names {sorted(instruction.flags.rules)}; each computed flag {computed}"
            " has one rule and no other flag has one"
        )
    copied = [flag for flag, effect in write.items() if effect == FlagEffect.COPIED]
    if bool(copied) != (instruction.flags.source is not None):
        raise LoadError(f"{instruction.path}: flags source is the value of the copied flags {copied}, and only of them")
    read = instruction.flags.read
    if isinstance(read, ConditionRead):
        for index, form in enumerate(instruction.forms):
            operand = form.operand(read.condition)
            if not isinstance(operand, TableOperand) or not isinstance(operand.table.get(), ConditionCodeTable):
                raise LoadError(
                    f"{instruction.path} form {index}: {read.condition} is no operand that selects a condition"
                )
    elif read is not None:
        if not read or len(set(read)) != len(read) or not set(read) <= set(fields):
            raise LoadError(f"{instruction.path}: flags read names {read}, not distinct FLAGS fields {fields}")


def _check_implicit(instruction: Instruction, form: Form, where: str) -> None:
    """A form names each register once among its fixed and implicit operands, and uses the stack at most once."""
    operands = instruction.implicit_operands(form)
    registers = [operand.target.get().path for operand in operands if isinstance(operand, ImplicitRegisterOperand)]
    registers += [operand.target.get().path for operand in form.fixed if isinstance(operand, FixedRegisterOperand)]
    if repeated := sorted({path for path in registers if registers.count(path) > 1}):
        raise LoadError(f"{where}: fixed and implicit operands name {repeated} more than once")
    if sum(isinstance(operand, StackOperand) for operand in operands) > 1:
        raise LoadError(f"{where}: one implicit operand uses the stack")


def _check_predicates(required: list[Ref[CpuidField]], availability: set[str], where: str) -> None:
    for item in required:
        if item.get().path in availability:
            raise LoadError(f"{where}: required_cpuid {item.path} is an availability bit, which the loader adds")
        if item.get().kind is not CpuidFieldKind.PREDICATE:
            raise LoadError(f"{where}: required_cpuid {item.path} is a number, not a predicate")


def _check_own_tables(instruction: Instruction, form: Form, attached: dict[int, Instruction], where: str) -> None:
    """A table attached to an instruction is selected only by that instruction's operands."""
    for operand in form.operands():
        if isinstance(operand, TableOperand):
            owner = attached.get(id(operand.table.get()))
            if owner is not None and owner is not instruction:
                raise LoadError(f"{where}: {operand.name} selects {operand.table.path}, a table of {owner.path}")


def form_requirements(registry: Registry, instruction: Instruction, form: Form) -> tuple[CpuidField, ...]:
    """The availability bits of the form's unit, the instruction's unit and every unit they depend on, then the
    mnemonic's and the form's required_cpuid.
    """
    pending = [registry.get(form.origin), registry.get(registry.origin(instruction.path))]
    units: list[Unit] = []
    while pending:
        unit = pending.pop(0)
        if isinstance(unit, Unit) and unit not in units:
            units.append(unit)
            pending.extend(dependency.get() for dependency in unit.depends)
    bits = [unit.availability.get() for unit in units if unit.availability is not None]
    fields = [
        *bits,
        *(item.get() for item in instruction.required_cpuid),
        *(item.get() for item in form.required_cpuid),
    ]
    return tuple({field.path: field for field in fields}.values())


INSTRUCTIONS = InstructionKind(
    "instructions",
    DirectoryLayout("instructions", "instruction", "instruction"),
    Collection[Name[Mnemonic], Instruction],
)
