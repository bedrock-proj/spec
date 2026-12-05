"""The TableGen files that the LLVM Bedrock target includes (`python3 -m bedrock.tablegen`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from jinja2 import Environment, StrictUndefined

from bedrock.cpuid.field.predicate import PredicateField
from bedrock.ea.profile import Profile
from bedrock.instruction import Instruction
from bedrock.instruction.operand import Operand
from bedrock.opcode_space import OpcodeSpace
from bedrock.register.group import RegisterGroup
from bedrock.specification import Isa
from bedrock.tablegen.cpuid.field.predicate import features
from bedrock.tablegen.ea.profile import encodings, pointer_group
from bedrock.tablegen.instruction import instructions
from bedrock.tablegen.instruction.operand import OperandRecords
from bedrock.tablegen.opcode_space import spaces
from bedrock.tablegen.register.group import registers
from bedrock.template import TemplateResolver

TEMPLATES = Path(__file__).resolve().parent


def _string(text: str) -> str:
    """`text` as a TableGen string literal."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _resolver(isa: Isa) -> TemplateResolver:
    """Templates for the types of the model and of this consumer, each extension's before the base ones."""
    environment = Environment(
        autoescape=False, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=True
    )
    environment.filters["td_string"] = _string
    roots: list[tuple[str, Path]] = []
    for unit in isa.units.elements:
        root = isa.root / unit.root_dir / "engine" / "bedrock" / unit.package_name / "tablegen"
        if not unit.is_base and root.is_dir():
            package = f"bedrock.{unit.package_name}"
            roots += [(f"{package}.tablegen", root), (package, root)]
    return TemplateResolver(
        environment, [*roots, ("bedrock.tablegen", TEMPLATES), ("bedrock", TEMPLATES)], extension=".td.j2"
    )


def generate(isa: Isa) -> dict[str, str]:
    """The generated `.td` files of `isa`, keyed by file name."""
    resolver = _resolver(isa)
    found_features = features(isa)
    records = OperandRecords()
    found_instructions = instructions(isa, records, found_features)

    def record(item: Any) -> str:
        return str(resolver.resolve(item, "record")(item))

    return {
        "BedrockGenFeatures.td": str(resolver.resolve(PredicateField, "render")(found_features)),
        "BedrockGenRegisters.td": str(
            resolver.resolve(RegisterGroup, "render")(
                registers(isa, records.fixed_registers.values(), pointer_group(isa))
            )
        ),
        "BedrockGenTables.td": str(resolver.resolve(OpcodeSpace, "render")(spaces(isa.opcode_space())))
        + str(resolver.resolve(Profile, "render")(encodings(isa))),
        "BedrockGenOperands.td": str(resolver.resolve(Operand, "render")(records, record)),
        "BedrockGenInstructions.td": str(resolver.resolve(Instruction, "render")(found_instructions)),
    }
