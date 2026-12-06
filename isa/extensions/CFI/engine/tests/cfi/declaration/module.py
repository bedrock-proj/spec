import pytest

from bedrock.cfi.declaration.control_register_fragment import ControlRegisterFragmentDeclaration
from bedrock.cfi.declaration.event.frame_fragment import ProcessorEventFrameFragmentDeclaration
from bedrock.cfi.declaration.module import ModuleDeclaration
from bedrock.declaration.main import load
from bedrock.isa.declaration.register.group import RegisterGroupDeclaration
from bedrock.isa.declaration.register.group_augments import RegisterGroupAugmentsDeclaration
from tests.specification import ISA, extension_files, files_read

CFI = ISA / "extensions/CFI"


def test_reads_cfi() -> None:
    module = load(ModuleDeclaration, CFI)
    assert type(module.event.frame) is ProcessorEventFrameFragmentDeclaration
    assert type(module.control_registers.items["UINFO"]) is ControlRegisterFragmentDeclaration
    groups = module.registers.groups.items
    assert type(groups["HIDDEN"].group) is RegisterGroupAugmentsDeclaration
    assert type(groups["LINK_KEY"].group) is RegisterGroupDeclaration
    assert len(module.instructions.items) == 8


def test_reads_every_cfi_file(monkeypatch: pytest.MonkeyPatch) -> None:
    assert files_read(monkeypatch, ModuleDeclaration, CFI) == extension_files(CFI)
