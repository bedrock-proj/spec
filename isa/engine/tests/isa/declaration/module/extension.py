from collections import Counter

import pytest

from bedrock.declaration.main import load
from bedrock.isa.declaration.module.extension import ExtensionModuleDeclaration
from tests.specification import ISA, files_read

WAIT = ISA / "extensions/WAIT"


def test_reads_wait() -> None:
    module = load(ExtensionModuleDeclaration, WAIT)
    assert len(module.instructions.items) == 2


def test_reads_every_wait_file(monkeypatch: pytest.MonkeyPatch) -> None:
    assert files_read(monkeypatch, ExtensionModuleDeclaration, WAIT) == Counter(WAIT.rglob("*.yaml"))
