"""FPTRANSA's part of the reference document: the accuracy contract on each approximate instruction's page, and the
contract IDs and result format of its discovery leaf.
"""

from __future__ import annotations

from pathlib import Path

from bedrock.document.cpuid import fixed_layout
from bedrock.document.instruction import InstructionSection
from bedrock.document.layout import Caption
from bedrock.fptransa.accuracy import RESULT, AccuracyContract
from bedrock.generator import Fragment
from bedrock.generator.document import Render
from bedrock.instruction import Instruction
from bedrock.instruction.kind import INSTRUCTIONS
from bedrock.unit import Unit

TEMPLATES = Path(__file__).parent / "templates"


def accuracy_contract(render: Render, instruction: Instruction) -> str | None:
    contract: AccuracyContract | None = getattr(instruction, "accuracy_contract", None)
    if contract is None:
        return None
    return render.template("accuracy_contract.tex.j2", contract=contract)


def contracts(render: Render, unit: Unit) -> str:
    """Each contract ID of the discovery leaf with its instruction (manual Table 16-10), and the result format."""
    instructions = unit.content(INSTRUCTIONS) or ()
    rows = sorted(
        (
            (instruction.accuracy_contract, instruction)
            for instruction in instructions
            if hasattr(instruction, "accuracy_contract")
        ),
        key=lambda row: row[0].contract_id,
    )
    return render.template(
        "accuracy_contracts.tex.j2",
        rows=rows,
        result=fixed_layout(render, Caption("Contract Result", "Contract Result", " "), RESULT),
    )


INSTRUCTION_SECTIONS = (InstructionSection(accuracy_contract),)
FRAGMENTS = (Fragment(Unit, "contracts", contracts),)
