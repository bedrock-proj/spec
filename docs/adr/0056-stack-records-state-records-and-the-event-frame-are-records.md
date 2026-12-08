# 0056. Stack records, state records and the event frame are records

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, instruction)

## Context

"A record gives the layout of implicit memory" (instruction_execution.tex). A stack record gives the layout of the stack memory that an instruction accesses; a state record is a memory record that holds the state of one owner; an event frame is the record of an event that the processor writes on the stack at event entry. All three have an alignment and slots from the lowest address. They were read with three types, so an instruction's implicit `record` pointed at records of three types. Where a record is in memory is not in the record: the implicit `kind` (`stack`, `memory`) gives it.

They differed in notation: the event frame had no `title` or `description`, and named its register slots (`SAVED_PC` and others) though nothing referenced the names; a stack record wrote a register slot as `register:` and a state record as `registers:`; the event frame has `payload_slots`, which its frame type chooses.

## Decision

- Stack records, state records and the event frame are read with one type, the record. Its file is `record.yaml` (0042): `isa/stack_records/<X>/record.yaml`, `isa/state_records/<X>/record.yaml` and the extensions' alike, and `isa/event/record.yaml`, whose path part is `frame`. CFI's addition to it is `isa/extensions/CFI/event/record.yaml`, joined at `isa/event` (0092). Directories, list files and references are unchanged.
- A record has `title`, `description`, `align`, `slots` and optional `payload_slots`. A slot is a reference set `{registers}`, a described slot `{name, description}`, or a layout slot `{name, description, layout}` with an optional `description`. A layout field of a record takes the `kind` words `event_code`, `frame_size`, `frame_type`, `presence` and `value`.
- The event frame has `title: "event frame"` and the `description` "The record of an event that the processor writes on the stack at event entry.", the first sentence of the event frames section with its subject dropped. Its six register slots have no `name` (0014).
- The register slots of stack records and of the event frame are written `registers:` (12 places).
- An instruction's implicit `record` is a record.
- The YAML was reopened for this change; no other sentence was added.

Decided by the user: the event frame and the stack record are the same ("Frame이랑 StackRecord랑 본질적으로 같은 거 아닐까"), with the file left in place; a stack record and a state record are one record, since neither says where it is ("어디에 놓이는지는 … 그 안에서는 선언 안 하니까"); the name record, which the specification uses, over the C term structure.

## Options considered

The implicit `record`:

| Criterion | An enum of the targets | Keys `stack_record` and `state_record` | One record type |
|---|---|---|---|
| YAML | Unchanged | 25 keys | 12 file names and 12 slot keys |
| `kind` and the target | Say the same thing twice | Say the same thing twice | `kind` gives the place, the record the layout |
| New names | None | None | `record`, from the specification |

The name:

| Criterion | record | structure |
|---|---|---|
| Use in the specification | 329 in the ISA (stack, state, return, frame record), 7 in the C ABI | C structs in the C ABI; 2 general uses in the ISA |
| Clash | None | The C ABI's structures; Rust's `struct` |
