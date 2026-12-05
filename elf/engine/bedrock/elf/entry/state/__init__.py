"""The state at the transfer to the entry point (U-164): each property of the program entry state table, and the
registers it is about. Each kind of property is in its own module under property/.
"""

from __future__ import annotations

from bedrock.declaration.entity import Entity
from bedrock.declaration.kind import Kind
from bedrock.elf.entry.state.property import EntryProperty
from bedrock.elf.entry.state.property.register.single import EntryRegister
from bedrock.elf.entry.state.property.register.stack import EntryStack
from bedrock.elf.entry.state.property.registers import EntryRegisters
from bedrock.elf.entry.state.property.words import EntryWords


class EntryState(Entity):
    """The state at the transfer to the entry point, a property per row of the entry state table."""

    pc: EntryRegister
    stack: EntryStack
    segments: EntryRegisters
    tls_base: EntryRegister
    readiness: EntryWords
    cleared: EntryRegisters
    stack_payload: EntryWords

    def properties(self) -> tuple[EntryProperty, ...]:
        """The properties in the order of the entry state table."""
        return (self.pc, self.stack, self.segments, self.tls_base, self.readiness, self.cleared, self.stack_payload)


ENTRY_STATE: Kind[EntryState] = Kind(model=EntryState, file="entry_state.yaml", required=True)
