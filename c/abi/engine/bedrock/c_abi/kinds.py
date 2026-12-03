"""The declaration kinds of the C ABI, in load order."""

from __future__ import annotations

from typing import Any

from bedrock.c_abi.atomic import ATOMIC_PRIMITIVES, RMW_LOWERINGS
from bedrock.c_abi.call_relocation import CALL_RELOCATIONS
from bedrock.c_abi.data_model import DATA_MODEL
from bedrock.c_abi.helper import HELPERS
from bedrock.c_abi.memory_order import MEMORY_ORDERS
from bedrock.c_abi.preservation import PRESERVATION
from bedrock.c_abi.returns import RETURNS
from bedrock.c_abi.stack import STACK
from bedrock.loader.kind import Kind
from bedrock.term.kind import TERMS

KINDS: tuple[Kind[Any, Any], ...] = (
    DATA_MODEL,
    PRESERVATION,
    RETURNS,
    STACK,
    HELPERS,
    CALL_RELOCATIONS,
    MEMORY_ORDERS,
    ATOMIC_PRIMITIVES,
    RMW_LOWERINGS,
    TERMS,
)
