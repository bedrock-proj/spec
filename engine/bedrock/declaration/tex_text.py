"""Pure string marker for declaration strings permitting inline TeX math."""

from __future__ import annotations

from typing import Any

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema


class TexText(str):
    """String subtype marking declaration prose/descriptions that may contain inline `$...$` math."""

    @classmethod
    def __get_pydantic_core_schema__(
        cls,
        _source_type: Any,
        _handler: GetCoreSchemaHandler,
    ) -> core_schema.CoreSchema:
        def _validate(value: str) -> TexText:
            if not isinstance(value, str):
                raise ValueError(f"expected str for TexText, got {type(value).__name__}")
            return cls(value)

        return core_schema.no_info_after_validator_function(_validate, core_schema.str_schema())
