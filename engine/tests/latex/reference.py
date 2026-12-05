"""Unit tests for `\\BedrockRef` resolution, prefix rules, and anchor checks (D2, D8, U-211)."""

from __future__ import annotations

import pytest

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.declaration.prose import ProseRef
from bedrock.latex.reference import format_reference, resolve_reference


class WordEntity(Entity):
    """Non-architectural named declaration."""


class ArchEntity(Entity):
    """Architectural declaration whose identifier is printed in monospace."""

    @property
    def is_architectural_name(self) -> bool:
        return True


def test_reference_resolution_prefix_and_anchor_filtering(tmp_path: object) -> None:
    from pathlib import Path as FsPath

    assert isinstance(tmp_path, FsPath)
    owner_prose_file = tmp_path / "isa/control_registers/ptcr/prose.tex"
    owner_prose = ProseRef(name="prose", file=owner_prose_file)
    reg = ArchEntity(name="PTCR")
    reg.bind_location(Path.parse("isa/control_registers/PTCR"), "cr.yaml", Path.parse("isa"), (owner_prose,))
    field = ArchEntity(name="PE")
    field.bind_location(Path.parse("isa/control_registers/PTCR#PE"), "cr.yaml", Path.parse("isa"))
    words = WordEntity(name="general-purpose registers", identifier="GENERAL")
    words.bind_location(Path.parse("isa/registers/GENERAL"), "reg.yaml", Path.parse("isa"))

    entities: dict[Path, Entity] = {
        reg.path: reg,
        field.path: field,
        words.path: words,
    }

    # Architectural field from another prose file gets owner prefix and code link when anchored.
    external = resolve_reference(
        "isa/control_registers/PTCR#PE",
        entities,
        anchored={field.path},
        where="isa/chapters/overview/chapter.tex",
    )
    assert format_reference(external) == r"\BedrockDeclCodeLink{bedrock:isa/control_registers/PTCR:PE}{PTCR.PE}"

    # Reference from owner's own prose drops prefix; missing from current document emits non-link code.
    own = resolve_reference(
        "isa/control_registers/PTCR#PE",
        entities,
        anchored=set(),
        prose_owner=reg,
        where=owner_prose.file.as_posix(),
    )
    assert format_reference(own) == r"\BedrockDeclCode{PE}"

    # Non-architectural word entity emits prose link or plain text.
    linked_words = resolve_reference("isa/registers/GENERAL", entities, anchored={words.path})
    assert (
        format_reference(linked_words)
        == r"\BedrockDeclLink{bedrock:isa/registers/GENERAL}{general-purpose registers}"
    )
    plain_words = resolve_reference("isa/registers/GENERAL", entities, anchored=set())
    assert format_reference(plain_words) == "general-purpose registers"


def test_unknown_reference_raises_load_error() -> None:
    with pytest.raises(LoadError, match="which no declaration has"):
        resolve_reference("isa/registers/MISSING", {}, anchored=set(), where="chapter.tex")
