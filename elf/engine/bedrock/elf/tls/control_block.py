"""The thread control block at the TLS base of a thread (U-161, U-235)."""

from __future__ import annotations

from bedrock.declaration.kind import Kind
from bedrock.elf.record import WordRecord


class ThreadControlBlock(WordRecord):
    """The thread control block at offset 0 of the TLS segment. The TLS block of the executable follows it."""


TCB: Kind[ThreadControlBlock] = Kind(model=ThreadControlBlock, file="tcb.yaml", required=True)
