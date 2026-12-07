# 0014. D13: An unnamed register slot takes its register's name

Status: Accepted
Date: 2026-12-06
Source: Inventory D13; conversation of 2026-12-06 (session 828cb3c3, messages 495–534)

## Context

Only stack records and state records have unnamed slots; event frames, frame types and ELF slots all have `name` (a frame writes `{name: SAVED_PC, register: .../PC}`). Unnamed slots are either one register (`{register: .../PC}`: LONG_RETURN, NEAR_RETURN, CFI's PROTECTED_* records) or a reference set (`{registers: ...}`, in state records: ranges such as R0–R15, F0–F15, V0–V31, or one register such as FLAGS, LPC, FFLAGS, LKL). Names point at these slots: TeX's `NEAR_RETURN#PC` (3) and `LONG_RETURN#PC` (4), and FP USER's PRESENCE fields (`slots: {start: F0, end: F15}`, `slots: FFLAGS`). A reference-set slot expands to one slot per register and cannot be named per slot in the YAML, so it takes register names under either option.

## Decision

An unnamed register slot takes the name of the register it holds: a `{register: ref}` slot is that register's name (`NEAR_RETURN#PC`); a `{registers: set}` slot expands to one slot per register, each with that register's name (`R0` to `R15`, `FFLAGS`). The YAML is unchanged. A state record presence field's `slots` are looked up among the expanded names. Step 3 checks that no two slots of one record share a name after expansion.

Decided by the user (option 1).

## Options considered

| Criterion | 1. Register names everywhere | 2. Single-register slots get `name` in the YAML |
|---|---|---|
| YAML | None | 13 single-register slots get `name:` (`{name: PC, register: .../PC}`) |
| Rules | One: an unnamed slot is named for its register | Two: `register:` slots require `name`; set slots use register names |
| Consistency with frames | Frames write `name`, records do not | `register:` slots have `name` everywhere |
| Checks | No duplicate names after expansion (none in the data) | Same |
| PRESENCE `slots` | Looked up after the sets are expanded | Same |
| Freeze | Kept | Reopens stack and state records |

Also noted then: a one-register slot is written `register:` in stack records and `registers:` (a one-element set) in state records.

## Consequences

- Expanding `{registers: {collection, range}}` needs the collection's members and order, so expansion and the duplicate check cross files and are outside the same-file checks (0040).
- Step 3 checks that a state record slot that saves registers takes their names, a member set expanded in its group's order as the record's module sees the group; that slot names do not repeat; that a member set names registers of its group; and that a presence field's `slots` names expanded slots. A stack record's register slot takes its register's name, and its names do not repeat.
