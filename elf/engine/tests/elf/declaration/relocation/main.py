from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.elf.declaration.relocation.calculation_string import RelocationCalculationString
from bedrock.elf.declaration.relocation.main import RelocationDeclaration
from bedrock.elf.declaration.relocation.place import RelocationPlaceDeclaration
from tests.specification import ELF, item_files

FILES = item_files((ELF / "relocations").glob("*/relocation.yaml"))


def test_relocations() -> None:
    assert len(FILES) == 69


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.parent.name)
def test_every_relocation_reads(path: Path) -> None:
    load(RelocationDeclaration, path)


def test_none_has_no_place() -> None:
    none = load(RelocationDeclaration, ELF / "relocations/R_BEDROCK_NONE/relocation.yaml")
    assert (none.number, none.bits, none.overflow, none.signed, none.places) == (0, 0, None, False, ())
    assert isinstance(none.calculation, RelocationCalculationString)


def test_a_place_is_a_word_or_one_record() -> None:
    places = load(RelocationDeclaration, ELF / "relocations/R_BEDROCK_BRDISP16S/relocation.yaml").places
    operand = places[0]
    assert isinstance(operand, RelocationPlaceDeclaration) and operand.operand == "relative_target"
    assert len(operand.instructions) == 4
    form = load(RelocationDeclaration, ELF / "relocations/R_BEDROCK_DISP16S/relocation.yaml").places[0]
    assert isinstance(form, RelocationPlaceDeclaration) and form.form is not None
    assert form.form.path == ("ea", "EA", "GPRDISP")
    assert any(place == "data" for path in FILES for place in load(RelocationDeclaration, path).places)


@pytest.mark.parametrize("place", ["code", {"symbol": "isa/instructions/NOP"}, {"operand": "displacement"}])
def test_rejects_a_place(place: object) -> None:
    with pytest.raises(ValidationError):
        RelocationDeclaration.model_validate(
            {"number": 0, "description": "d", "calculation": "0", "bits": 0, "places": [place]}
        )


def test_rejects_an_unknown_bit_word() -> None:
    with pytest.raises(ValidationError):
        RelocationDeclaration.model_validate({"number": 0, "description": "d", "calculation": "0", "bits": "sleb128"})
