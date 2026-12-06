"""The letter that marks a field's bits in a bit pattern."""

from typing import Annotated

from pydantic import StringConstraints

BitLayoutFieldLetter = Annotated[str, StringConstraints(pattern=r"^[A-Za-z]$")]
