from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.load_error import DeclarationLoadError
from bedrock.declaration.main import load
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.control_register import ControlRegisterDeclaration
from bedrock.isa.declaration.register.reset import RegisterResetDeclaration
from tests.specification import ISA, read_mapping

BASE_FILES = sorted(path for path in (ISA / "control_registers").glob("*/control_register.yaml"))


def test_base_has_control_registers() -> None:
    assert len(BASE_FILES) == 33


@pytest.mark.parametrize("path", BASE_FILES, ids=lambda path: path.parent.name)
def test_every_base_control_register_reads(path: Path) -> None:
    load(ControlRegisterDeclaration, path.parent)


def test_inline_layout_keeps_enumerators() -> None:
    register = load(ControlRegisterDeclaration, ISA / "control_registers/PTCR")
    assert register.selector == 0x0000
    assert isinstance(register.layout, GenericBitLayoutPatternDeclaration)
    assert [value.name for value in register.layout.fields[1].values] == ["LA45", "LA56"]


def test_layout_reference_is_parsed() -> None:
    layouts = [load(ControlRegisterDeclaration, path.parent).layout for path in BASE_FILES]
    references = [layout for layout in layouts if isinstance(layout, SpecificationReferenceDeclaration)]
    assert len(references) == 11
    assert all(reference.path[:2] == ("registers", "formats") for reference in references)


def test_reset_forms() -> None:
    resets = {path.parent.name: load(ControlRegisterDeclaration, path.parent).reset for path in BASE_FILES}
    assert sum(isinstance(reset, RegisterResetDeclaration) for reset in resets.values()) == 2
    assert list(resets.values()).count("implementation") == 1


def _base_data(name: str) -> dict[str, object]:
    path = ISA / f"control_registers/{name}/control_register.yaml"
    return read_mapping(path)


def test_rejects_an_unknown_key() -> None:
    with pytest.raises(ValidationError):
        ControlRegisterDeclaration.model_validate({**_base_data("PTCR"), "width": 64})


def test_rejects_a_string_selector() -> None:
    with pytest.raises(ValidationError):
        ControlRegisterDeclaration.model_validate({**_base_data("PTCR"), "selector": "0x0000"})


def test_rejects_a_word_it_does_not_know() -> None:
    with pytest.raises(ValidationError):
        ControlRegisterDeclaration.model_validate({**_base_data("PTCR"), "access": "write_only"})


def test_cfi_fragment_is_not_a_base_control_register() -> None:
    with pytest.raises(DeclarationLoadError):
        load(ControlRegisterDeclaration, ISA / "extensions/CFI/control_registers/UINFO")
