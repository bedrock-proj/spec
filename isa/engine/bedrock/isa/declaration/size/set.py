"""A size set in `size.yaml`: the field value that encodes each size it names."""

from collections.abc import Mapping
from typing import cast

from pydantic import model_validator

from bedrock.declaration.main import Declaration


class SizeSetDeclaration(Declaration):
    """The field value that encodes each size, by size name."""

    encodings: Mapping[str, int]

    @model_validator(mode="before")
    @classmethod
    def _wrap(cls, data: object) -> object:
        # YAML writes the mapping itself, so every mapping is taken as the encodings and wrapped: build a set from the
        # mapping (`SizeSetDeclaration.model_validate({...})`), as YAML does, not by keyword (`encodings={...}` fails).
        return {"encodings": cast(object, data)} if isinstance(data, Mapping) else data
