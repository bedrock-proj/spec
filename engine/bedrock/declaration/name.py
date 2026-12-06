"""A name a declaration writes where a reference could also stand."""

from typing import Annotated

from pydantic import StringConstraints

# A name has no `/` or `#`, so a reference written without `!ref` is not taken as a name.
DeclarationName = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_]+$")]
