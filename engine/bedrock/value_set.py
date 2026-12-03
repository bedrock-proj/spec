from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, PlainValidator, model_validator

from bedrock.local_name import LOCAL_NAME


class ValueRange(BaseModel):
    """Values start..end, both inclusive."""

    model_config = ConfigDict(extra="forbid")

    start: int
    end: int

    @model_validator(mode="after")
    def _ordered(self) -> ValueRange:
        if self.start > self.end:
            raise ValueError(f"range start {self.start} is greater than end {self.end}")
        return self

    def values(self) -> range:
        """The values of the range, in order."""
        return range(self.start, self.end + 1)


def _relative_name(value: object) -> str:
    if not isinstance(value, str) or not LOCAL_NAME.fullmatch(value):
        raise ValueError(f"not a value name: {value!r}")
    return value


RelativeName = Annotated[str, PlainValidator(_relative_name)]

# Names are resolved against the table the using field points at; ranges are plain integers.
ValueSet = list[ValueRange | RelativeName]
