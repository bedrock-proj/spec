"""The thread control block (elf-abi/thread-local-storage, U-161, U-235)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.specification import ElfAbi
from bedrock.elf.tls.control_block import ThreadControlBlock


def test_words_and_their_offsets(elf: ElfAbi) -> None:
    tcb = elf.require(Path.parse("elf/TCB"), ThreadControlBlock)
    assert [(row.offset, row.slot.name) for row in tcb.rows()] == [(0, "self"), (8, "reserved")]
    assert tcb.size() == 16


def test_slot_named_twice(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="duplicate key"):
        changed(("elf/tcb.yaml", "  reserved:", "  self:"))
