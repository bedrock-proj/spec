"""Terminology declarations (`terms/term.yaml` + `<term>/term.yaml`)."""

from __future__ import annotations

from collections.abc import Iterable

from pydantic import Field

from bedrock.declaration.entity import Entity
from bedrock.declaration.kind import Kind
from bedrock.declaration.tex_text import TexText


class Term(Entity):
    """A reader-prerequisite concept defined in the specification's Terminology chapter (U-131, U-191)."""

    definition: TexText = Field(min_length=1)


TERMS: Kind[Term] = Kind(model=Term, plural="terms", noun="term")


def in_name_order(terms: Iterable[Term]) -> tuple[Term, ...]:
    """Terms in the order of the Terminology chapter: by name, ignoring case."""
    return tuple(sorted(terms, key=lambda term: term.name.casefold()))
