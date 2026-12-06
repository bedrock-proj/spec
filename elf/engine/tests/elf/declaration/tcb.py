import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.elf.declaration.tcb import TcbDeclaration
from tests.specification import ELF


def test_tcb_reads() -> None:
    tcb = load(TcbDeclaration, ELF / "tcb.yaml")
    assert (tcb.align, [slot.name for slot in tcb.slots]) == (16, ["self", "reserved"])


def test_rejects_a_missing_alignment() -> None:
    with pytest.raises(ValidationError):
        TcbDeclaration.model_validate({"slots": []})
