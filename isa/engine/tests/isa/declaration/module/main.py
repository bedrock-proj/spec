import shutil
from collections import Counter
from pathlib import Path

import pytest
from pydantic import ValidationError

import bedrock.declaration.main
from bedrock.declaration.load_error import DeclarationLoadError
from bedrock.declaration.main import load
from bedrock.isa.declaration.instruction.collection import InstructionCollectionDeclaration
from bedrock.isa.declaration.module.main import ModuleDeclaration
from tests.specification import ISA


def test_reads_the_base_module() -> None:
    module = load(ModuleDeclaration, ISA)
    assert list(module.instructions.items)[:3] == ["ABS", "ADC", "ADD"]
    assert module.event.classes.items["NMI"].events is None
    events = module.event.classes.items["EXCEPTION"].events
    assert events is not None
    assert events.items["EXECUTION_BREAKPOINT"].own_error_code is not None
    assert module.cpuid.items["IMPLEMENTATION"].leaves.items["DIRECTORY"].indices is None
    assert module.extensions.names == ["FP", "FPTRANSA", "VECTOR", "VECTORFP", "WAIT", "CFI"]


def test_reads_every_base_file(monkeypatch: pytest.MonkeyPatch) -> None:
    read = bedrock.declaration.main.read_yaml
    paths: list[Path] = []

    def recorded(path: Path) -> object:
        paths.append(path)
        return read(path)

    monkeypatch.setattr(bedrock.declaration.main, "read_yaml", recorded)
    load(ModuleDeclaration, ISA)
    engine = ISA / "engine"
    extensions = ISA / "extensions"
    expected = {
        path
        for path in ISA.rglob("*.yaml")
        if engine not in path.parents and (path.parent == extensions or extensions not in path.parents)
    }
    assert Counter(paths) == Counter(expected)


def _instructions(directory: Path) -> None:
    for name in ("ADD", "CMP"):
        shutil.copytree(ISA / "instructions" / name, directory / name)
    (directory / "instruction.yaml").write_text("[ADD, CMP]\n")


def test_operand_scopes_stay_in_their_file(tmp_path: Path) -> None:
    _instructions(tmp_path)
    assert list(load(InstructionCollectionDeclaration, tmp_path).items) == ["ADD", "CMP"]
    cmp = tmp_path / "CMP/instruction.yaml"
    # `dst` is an operand of ADD, read just before; CMP has no `dst`.
    cmp.write_text(cmp.read_text().replace('syntax: "CMP.{size} {rhs}, {lhs}"', 'syntax: "CMP.{size} {rhs}, {dst}"', 1))
    with pytest.raises(DeclarationLoadError) as caught:
        load(InstructionCollectionDeclaration, tmp_path)
    (error,) = caught.value.exceptions
    assert isinstance(error, ValidationError)
    assert error.__notes__ == [str(cmp)]
    assert error.error_count() == 1
    assert "dst" in str(error)
