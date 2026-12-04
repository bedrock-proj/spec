"""Unit tests for loading real specification terminology declarations."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec, load_directory
from bedrock.term import TERMS, Term

SPEC_ROOT = FsPath(__file__).resolve().parents[2]


class _TermSpec(Spec):
    pass


@pytest.mark.parametrize(
    ("directory", "owner"),
    [
        ("isa", "isa"),
        ("elf", "elf"),
        ("c/abi", "c/abi"),
    ],
)
def test_load_real_terms(directory: str, owner: str) -> None:
    root_path = Path.parse(owner)
    spec = _TermSpec(SPEC_ROOT, root_path)
    terms = load_directory(spec, TERMS, directory, root_path)
    assert len(terms) > 0
    assert all(isinstance(term, Term) and term.definition for term in terms)
    assert all(not term.is_architectural_name for term in terms)


def test_empty_term_definition_raises(tmp_path: FsPath) -> None:
    (tmp_path / "isa/terms/bad").mkdir(parents=True)
    (tmp_path / "isa/terms/term.yaml").write_text("- bad\n", encoding="utf-8")
    (tmp_path / "isa/terms/bad/term.yaml").write_text("name: bad\ndefinition: ''\n", encoding="utf-8")

    spec = _TermSpec(tmp_path, Path.parse("isa"))
    with pytest.raises(LoadError):
        load_directory(spec, TERMS, "isa", Path.parse("isa"))
