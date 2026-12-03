"""The declaration kinds of the C ABI, in load order."""

from __future__ import annotations

from typing import Any

from bedrock.c_abi.data_model import DATA_MODEL
from bedrock.c_abi.preservation import PRESERVATION
from bedrock.c_abi.returns import RETURNS
from bedrock.loader.kind import Kind

KINDS: tuple[Kind[Any, Any], ...] = (DATA_MODEL, PRESERVATION, RETURNS)
