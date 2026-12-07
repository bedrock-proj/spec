# 0057. A control register is a register

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, instruction)

## Context

An instruction's implicit `register` pointed at a register (579 places) or a control register (20 places), which were read with two types. A register is selected in its namespace by its `encoding` (in a register group, through an encoding field); a control register is selected in its namespace by its `selector` (through the selector payload of RDCR and WRCR). Both have `description`, `layout` and `reset`, and `reset` was already one type. The specification calls a control register "the register", and events.tex gives the reset values of "each register and each control register" together.

## Decision

- A control register is read with the register's type. Its `selector` is its `encoding`, and `access` is a key of the register type.
- The control registers stay in `isa/control_registers/`, which has a chapter of its own; they are not a register group. Their files are `register.yaml` and `register.tex`, the register type's own files (0042). The list files keep their names; the base's is a record with the selector field and the names (0079, 0080).
- The DWARF row `control_registers: selector` is unchanged; it names the root's `control_registers` child, and the word `selector` is the term debugging.tex uses for the encoding. RDCR and WRCR take the selector in a layout field `kind: control_register` (0079).
- An instruction's implicit `register` is a register.
- The YAML was reopened for this change; no sentence was added.

Decided by the user: a control register is in essence a register, and a register has a selector too ("컨트롤 레지스터는 본질적으로 레지스터 아님?", "그냥 레지스터도 셀렉터 있잖아"); the type is shared and the location kept (A).

## Options considered

| Criterion | The location kept; the type shared | A register group `isa/registers/CONTROL` |
|---|---|---|
| Item files | Renamed to `register.yaml` and `register.tex` in place | Moved and renamed |
| References | Unchanged | 307 places rewritten |
| Group `description` | None needed | One new sentence |
| RDCR and WRCR payload | Unchanged | `group: !ref` added |
| DWARF row | Unchanged | A new key |
| The meaning | A register outside the register groups | A register group like the others |
