"""FPTRANSA's part of the reference document: the accuracy contract on each approximate instruction's page."""

from __future__ import annotations

from pathlib import Path

from bedrock.document.instruction import InstructionSection
from bedrock.fptransa.accuracy import AccuracyContract
from bedrock.generator.document import Render
from bedrock.instruction import Instruction

TEMPLATES = Path(__file__).parent / "templates"


def accuracy_contract(render: Render, instruction: Instruction) -> str | None:
    contract: AccuracyContract | None = getattr(instruction, "accuracy_contract", None)
    if contract is None:
        return None
    return render.template("accuracy_contract.tex.j2", contract=contract)


INSTRUCTION_SECTIONS = (InstructionSection(accuracy_contract),)
