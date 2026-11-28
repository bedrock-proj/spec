from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class MnemonicAlias(BaseModel):
    """Another spelling of the mnemonic that fixes its mnemonic operand to the table value named value (REP for
    REPcc with condition T).
    """

    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=r"^[A-Z][A-Z0-9]*$")
    value: str = Field(min_length=1)
