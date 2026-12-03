"""FPTRANSA's part of the Sail model, as the FPTRANSA Discovery section gives: the result of each contract ID in the
discovery leaf of the unit that declares the instruction, and the PRESENT check of each approximate instruction, which
raises INVALID_OPERAND_RELATION before any access to an operand or to floating-point state. Then the check of an
implementation result against the declared properties of its contract (U-276).
"""

from __future__ import annotations

from fractions import Fraction

from bedrock.fptransa.accuracy import RESULT, AccuracyContract, Monotonic, Range, value_real
from bedrock.instruction import Instruction
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.isa import IsaSpec
from bedrock.sail.cpuid import DiscoveryResult, result_function
from bedrock.unit import ExtensionUnit, Unit

# The bounds of each ULP field of a present contract.
_BOUNDS = (0x0001, 0x0400)
_EVENT = "INVALID_OPERAND_RELATION"
(_PRESENT,) = [field for field in RESULT if field.name == "PRESENT"]


def _contract(instruction: Instruction) -> AccuracyContract | None:
    return getattr(instruction, "accuracy_contract", None)


def discovery_results(unit: ExtensionUnit) -> list[DiscoveryResult]:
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


def _real(value: Fraction) -> str:
    numerator = f"to_real({value.numerator})" if value >= 0 else f"(to_real(0) - to_real({-value.numerator}))"
    return numerator if value.denominator == 1 else f"{numerator} / to_real({value.denominator})"


def _bound(text: str) -> str:
    found = value_real(text)
    return "None()" if found is None else f"Some({_real(found)})"


def _checks(contract: AccuracyContract) -> list[str]:
    """The Sail conditions that one source x and its result show of the properties of a contract: each range, and for
    each monotonic interval each anchor with a finite source in the interval and one finite result.
    """
    checks = []
    for found in contract.properties:
        if isinstance(found, Range):
            interval = found.interval()
            checks.append(f"fptransa_in_range(result, {_bound(interval.low)}, {_bound(interval.high)})")
        elif isinstance(found, Monotonic):
            interval = found.interval()
            low, high = (interval.low, interval.high) if interval is not None else ("-inf", "+inf")
            low_real, high_real = value_real(low), value_real(high)
            for anchor in contract.anchors:
                source, results = value_real(anchor.source), anchor.results()
                if source is None or len(results) != 1 or (value := value_real(results[0])) is None:
                    continue
                if (low_real is not None and source < low_real) or (high_real is not None and source > high_real):
                    continue
                increasing = "true" if found.monotonic == "nondecreasing" else "false"
                checks.append(
                    f"fptransa_monotonic(x, {_bound(low)}, {_bound(high)}, {_real(source)}, result, {_real(value)},"
                    f" {increasing})"
                )
    return checks


def functions(spec: IsaSpec) -> list[str]:
    """fptransa_properties(contract, source, result): whether the result of the implementation for the source keeps
    the properties of the contract that one result shows. Symmetry and the order of two results need more than one
    result.
    """
    arms = []
    for unit in spec.extensions:
        for instruction in unit.content(INSTRUCTIONS) or ():
            contract = _contract(instruction)
            if contract is None:
                continue
            checks = list(dict.fromkeys(_checks(contract)))
            arms.append(f"    {contract.contract_id} => {' & '.join(checks) if checks else 'true'},")
    if not arms:
        return []
    return [
        "function fptransa_properties(contract, source, result) = {",
        "  let x = fptransa_value(source);",
        "  match contract {",
        *arms,
        "    _ => true,",
        "  }",
        "}",
        "",
    ]
