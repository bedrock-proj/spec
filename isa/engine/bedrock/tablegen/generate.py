"""The generated files: their names and what each holds."""

from __future__ import annotations

import importlib
from pathlib import Path
from types import ModuleType
from typing import Any

from bedrock.instruction import Instruction
from bedrock.instruction.kind import InstructionKind
from bedrock.isa import IsaSpec
from bedrock.tablegen import REPRESENTATIVE, table
from bedrock.tablegen.feature import Features
from bedrock.tablegen.instruction import Instructions, decoder_tables, header_classes
from bedrock.tablegen.operand import Definitions, OperandRenderer, Renderers
from bedrock.tablegen.operand.body import NextInstructionRenderer
from bedrock.tablegen.operand.ea import EaRenderer
from bedrock.tablegen.operand.register import FixedRegisterRenderer, RegisterPairRenderer, RegisterRenderer
from bedrock.tablegen.operand.split import FixedSizeRenderer, SizeRenderer, TableRenderer
from bedrock.tablegen.operand.value import (
    ControlRegisterRenderer,
    CpuidIndexRenderer,
    FixedImmediateRenderer,
    ImmediateRenderer,
    RelativeTargetRenderer,
)
from bedrock.tablegen.register import Registers
from bedrock.tablegen.td import file

# An extension's TableGen part: isa/extensions/<dir>/engine/bedrock/<dir>/tablegen.py and its RENDERERS.
EXTENSION_MODULE = "bedrock.{directory}.tablegen"

RENDERERS: tuple[OperandRenderer[Any], ...] = (
    SizeRenderer(),
    FixedSizeRenderer(),
    TableRenderer(),
    RegisterRenderer(),
    RegisterPairRenderer(),
    FixedRegisterRenderer(),
    ImmediateRenderer(),
    FixedImmediateRenderer(),
    RelativeTargetRenderer(),
    CpuidIndexRenderer(),
    ControlRegisterRenderer(),
    NextInstructionRenderer(),
    EaRenderer(),
)


def _extension_modules(spec: IsaSpec) -> list[ModuleType]:
    modules = []
    for unit in spec.extensions:
        try:
            modules.append(importlib.import_module(EXTENSION_MODULE.format(directory=Path(unit.root).name)))
        except ModuleNotFoundError:
            continue
    return modules


def instructions(spec: IsaSpec) -> list[Instruction]:
    return [
        instruction
        for unit in spec.units
        for kind, content in unit.contents()
        if isinstance(kind, InstructionKind)
        for instruction in content
    ]


def generate(spec: IsaSpec) -> dict[str, str]:
    """Each generated file by its name in the target's Generated directory."""
    every = instructions(spec)
    renderers = Renderers(
        RENDERERS
        + tuple(renderer for module in _extension_modules(spec) for renderer in getattr(module, "RENDERERS", ()))
    )
    registers = Registers(spec)
    definitions = Definitions(registers)
    features = Features(spec, every)
    builder = Instructions(renderers, definitions, features, table.opcode_space_table(spec).length.field)
    records = [
        record for instruction in every if instruction.name in REPRESENTATIVE for record in builder.records(instruction)
    ]
    return {
        "BedrockGenFeatures.td": file(features.records()),
        "BedrockGenRegisters.td": file(registers.all_records())
        + f"\ndefm : RemapAllTargetPseudoPointerOperands<{Registers.group_class(table.pointer_group(spec))}>;\n",
        "BedrockGenTables.td": file(table.records(spec)),
        "BedrockGenOperands.td": file([*definitions.records.values(), *definitions.allowed_records()]),
        "BedrockGenInstructions.td": file(
            records + builder.alias_records() + decoder_tables(builder.widths),
            header_classes({space.bytes * 8 for space in table.opcode_space_table(spec).spaces}),
        ),
    }
