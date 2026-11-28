from __future__ import annotations

from enum import StrEnum


class SavedPc(StrEnum):
    """The PC that entry saves for an exception."""

    INSTRUCTION = "instruction"
    FOLLOWING = "following"
    FAILED_DELIVERY = "failed_delivery"
    ERROR_CODE = "error_code"
