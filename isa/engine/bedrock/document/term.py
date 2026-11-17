"""The terminology: every unit's terms in one alphabetical list (U-131)."""

from __future__ import annotations

from bedrock.generator.document import Render
from bedrock.term import Term
from bedrock.unit import Unit


def terms(render: Render, base: Unit) -> str:
    found = sorted((entity for entity in render.entities if isinstance(entity, Term)), key=lambda t: t.name.casefold())
    return render.template("terms.tex.j2", terms=found, prose={term.path: render.prose(term) for term in found})
