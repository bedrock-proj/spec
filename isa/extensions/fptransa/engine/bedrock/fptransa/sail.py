"""FPTRANSA's part of the Sail model, as the FPTRANSA Discovery section gives: the result of each contract ID in the
discovery leaf of the unit that declares the instruction, and the PRESENT check of each approximate instruction, which
raises INVALID_OPERAND_RELATION before any access to an operand or to floating-point state.
"""

from __future__ import annotations

from bedrock.fptransa.accuracy import RESULT, AccuracyContract
from bedrock.instruction import Instruction
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.isa import IsaSpec
from bedrock.sail.cpuid import DiscoveryResult, result_function
from bedrock.unit import Unit

# The bounds of each ULP field of a present contract.
_BOUNDS = (0x0001, 0x0400)
_EVENT = "INVALID_OPERAND_RELATION"
(_PRESENT,) = [field for field in RESULT if field.name == "PRESENT"]


def _contract(instruction: Instruction) -> AccuracyContract | None:
    return getattr(instruction, "accuracy_contract", None)


def discovery_results(unit: Unit) -> list[DiscoveryResult]:
    """The result of the contract ID of each instruction of the unit with an accuracy contract, named by the
    instruction.
    """
    low, high = _BOUNDS
    bounded = " & ".join(
        f"{low} <= unsigned(value[{field.name}]) & unsigned(value[{field.name}]) <= {high}"
        for field in RESULT
        if field is not _PRESENT
    )
    constraint = f"value[{_PRESENT.name}] == 0b0 | ({bounded})"
    return [
        DiscoveryResult(contract.contract_id, instruction.identity, RESULT, constraint)
        for instruction in unit.content(INSTRUCTIONS) or ()
        if (contract := _contract(instruction)) is not None
    ]


def execute_checks(spec: IsaSpec, instruction: Instruction) -> list[str]:
    if _contract(instruction) is None:
        return []
    owner = spec.registry.get(spec.registry.origin(instruction.path))
    assert isinstance(owner, Unit)
    present = f"{result_function(owner.identity, instruction.identity)}()[{_PRESENT.msb} .. {_PRESENT.lsb}]"
    return [f"if {present} == 0b0 then raise_event({_EVENT});"]
