"""Terms: the unit a term belongs to declares it, and the document's terminology collects them."""

from __future__ import annotations

from pydantic import Field

from bedrock.entity import Entity


class Term(Entity):
    """A concept a reader needs from outside the document (U-191), and its short definition. The name is the term
    in words; the identifier names it in paths.
    """

    definition: str = Field(min_length=1)
