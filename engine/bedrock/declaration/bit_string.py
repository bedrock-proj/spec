"""A bit string: `0`, `1`, `_` for an unused bit, or a field letter, most significant bit first."""

from typing import Annotated

from pydantic import StringConstraints

BitString = Annotated[str, StringConstraints(pattern=r"^[01_A-Za-z]+$")]
