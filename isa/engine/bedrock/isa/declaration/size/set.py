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
        # YAML writes the mapping itself; keyword construction hands over `encodings`.
        if not isinstance(data, Mapping):
            return data
        mapping = cast(Mapping[object, object], data)
        return mapping if set(mapping) == {"encodings"} else {"encodings": mapping}
