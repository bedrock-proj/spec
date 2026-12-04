"""The generated files: their names and what each holds."""

from __future__ import annotations

from types import ModuleType
from typing import Any

from bedrock.bits import BYTE
from bedrock.instruction import Instruction
from bedrock.isa import IsaSpec
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.tablegen import table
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
ENGINE_PART = "tablegen"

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
    return [module for unit in spec.extensions if (module := unit.engine_module(ENGINE_PART)) is not None]


def generate(spec: IsaSpec) -> dict[str, str]:
    """Each generated file by its name in the target's Generated directory."""
    every = spec.registry.all(Instruction)
    modules = _extension_modules(spec)
    renderers = Renderers(
        RENDERERS + tuple(renderer for module in modules for renderer in getattr(module, "RENDERERS", ()))
    )
    kinds = table.KINDS | {
        kind: name for module in modules for kind, name in getattr(module, "EA_FORM_KINDS", {}).items()
    }
    registers = Registers(spec)
    definitions = Definitions(registers)
    features = Features(spec, every)
    builder = Instructions(renderers, definitions, features, spec.registry.one(OpcodeSpaceTable))
    records = [record for instruction in every for record in builder.records(instruction)]
    return {
        "BedrockGenFeatures.td": file(features.records()),
        "BedrockGenRegisters.td": file(registers.all_records())
        + f"\ndefm : RemapAllTargetPseudoPointerOperands<{Registers.group_class(table.pointer_group(spec))}>;\n",
        "BedrockGenTables.td": file(table.records(spec, kinds)),
        "BedrockGenOperands.td": file([*definitions.records.values(), *definitions.allowed_records()]),
        "BedrockGenInstructions.td": file(
            records + builder.relation_records() + builder.alias_records() + decoder_tables(builder.widths),
            header_classes({space.bytes * BYTE for space in spec.registry.one(OpcodeSpaceTable).spaces}),
        ),
    }
