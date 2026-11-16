from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from bedrock.bits import BitPatternField


class Variant(BaseModel):
    """One encoding of a form. The variants of a form differ only in their encoding and payload widths."""

    model_config = ConfigDict(extra="forbid")

    encoding: BitPatternField
