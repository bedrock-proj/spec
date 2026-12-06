from collections import Counter

import pytest

from bedrock.cfi.declaration.control_register_fragment import ControlRegisterFragmentDeclaration
from bedrock.cfi.declaration.event.frame_fragment import ProcessorEventFrameFragmentDeclaration
from bedrock.cfi.declaration.module import ModuleDeclaration
from bedrock.declaration.main import load
from tests.specification import ISA, files_read

CFI = ISA / "extensions/CFI"


def test_reads_cfi() -> None:
    module = load(ModuleDeclaration, CFI)
    assert type(module.event.frame) is ProcessorEventFrameFragmentDeclaration
    assert type(module.control_registers.items["UINFO"]) is ControlRegisterFragmentDeclaration
    groups = module.registers.groups.items
    assert groups["HIDDEN"].group is None
    assert groups["LINK_KEY"].group is not None
    assert len(module.instructions.items) == 8


def test_reads_every_cfi_file(monkeypatch: pytest.MonkeyPatch) -> None:
    assert files_read(monkeypatch, ModuleDeclaration, CFI) == Counter(CFI.rglob("*.yaml"))
