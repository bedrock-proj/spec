"""Terms: the unit a term belongs to declares it, and the document glossary collects them."""

from __future__ import annotations

from pydantic import Field

from bedrock.entity import Entity


class Term(Entity):
    """A term and its short definition; a longer explanation goes in term.tex beside it.

    The name is the term as the manual writes it, so it may have spaces, hyphens, slashes and a parenthesized
    abbreviation.
    """

    name: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9 ()/_-]*$")
    definition: str = Field(min_length=1)
