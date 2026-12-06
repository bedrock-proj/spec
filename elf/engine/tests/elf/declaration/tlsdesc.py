import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.elf.declaration.tlsdesc import TlsDescriptorCodeSequenceDeclaration, TlsDescriptorDeclaration
from tests.specification import ELF


def test_tls_descriptor_reads() -> None:
    descriptor = load(TlsDescriptorDeclaration, ELF / "tlsdesc.yaml")
    assert (descriptor.align, [slot.name for slot in descriptor.slots]) == (16, ["function", "argument"])
    call = descriptor.sequences[1].call
    assert (call.assembly, call.relocation.path) == ("CALL [R0]", ("relocations", "R_BEDROCK_TLSDESC_CALL"))
    assert descriptor.sequences[1].relaxed == "MOV.Q variable@tls_offset64, R0"


def test_rejects_a_call_written_as_assembly_only() -> None:
    with pytest.raises(ValidationError):
        TlsDescriptorCodeSequenceDeclaration.model_validate(
            {"descriptor": "LEA.Q [PC + variable@tlsdesc_gotpcrel32s], R0", "call": "CALL [R0]", "relaxed": "NOP"}
        )
