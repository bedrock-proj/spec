import pytest

from bedrock.declaration.main import load
from bedrock.fp.declaration.module import ModuleDeclaration
from bedrock.isa.declaration.register.group import RegisterGroupDeclaration
from bedrock.isa.declaration.register.group_augments import RegisterGroupAugmentsDeclaration
from tests.specification import ISA, extension_files, files_read

FP = ISA / "extensions/FP"


def test_reads_fp() -> None:
    module = load(ModuleDeclaration, FP)
    groups = module.registers.groups.items
    assert type(groups["HIDDEN"].group) is RegisterGroupAugmentsDeclaration
    assert type(groups["FLOAT"].group) is RegisterGroupDeclaration
    events = module.event.classes.items["EXCEPTION"].events
    assert events.items["FLOATING_POINT_EXCEPTION"].own_error_code is not None
    assert len(module.instructions.items) == 50


def test_reads_every_fp_file(monkeypatch: pytest.MonkeyPatch) -> None:
    assert files_read(monkeypatch, ModuleDeclaration, FP) == extension_files(FP)
