import pytest

from bedrock.declaration.main import load
from bedrock.isa.declaration.module.extension import ModuleExtensionDeclaration
from tests.specification import ISA, extension_files, files_read

WAIT = ISA / "extensions/WAIT"


def test_reads_wait() -> None:
    module = load(ModuleExtensionDeclaration, WAIT)
    assert len(module.instructions.items) == 2


def test_reads_every_wait_file(monkeypatch: pytest.MonkeyPatch) -> None:
    assert files_read(monkeypatch, ModuleExtensionDeclaration, WAIT) == extension_files(WAIT)
