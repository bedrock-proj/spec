# 0054. Word means only the size W

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, trigger_slot)

## Context

`isa/size.yaml` defines `W` with `title: Word` and `bytes: 2`. The specification also used "word" for other things:
- the three 64-bit parts of a trigger (`isa/trigger_slot.yaml` `words`, `DTRSEL`, `DTRDATA`, the debug chapter);
- the 64-identity parts of the interrupt file (`ISEL#WORD`, `ISEL`, `IDATA`);
- the parts of the TCB and of a TLS descriptor, which `elf/tcb.yaml` and `elf/tlsdesc.yaml` already name `slots`;
- the frame record and the stack rows of the C ABI;
- the low half of a 128-bit value;
- a relocation's place in data ("data word", `places: [data]`), of 8 to 64 bits.

Elsewhere the specification calls a named or numbered place in a record or array a slot: frame slots, payload slots, state and stack record slots, GOT slots, argument slots. Other architectures do not call a trigger's parts words. RISC-V has the trigger data registers `tdata1`–`tdata3` selected by `tselect`, and Arm has breakpoint and watchpoint value and control registers.

## Decision

"Word" means only the size W. The YAML was reopened for these changes; no new sentence was added.
- **Trigger.** A trigger slot is a trigger, and its 64-bit parts are slots.
  - `isa/trigger_slot.yaml` is `isa/trigger.yaml`, with `slots` in place of `words`; `bank` is unchanged.
  - `DTRSEL#SLOT` is `DTRSEL#TRIGGER`, `DEBUG_TRIGGERS/PARAMETERS#SLOT_COUNT` is `#TRIGGER_COUNT`, and the error code field `TRIGGER_SLOT` is `TRIGGER`.
  - `DTRSEL#BANK` is unchanged, and field letters are unchanged.
- **Interrupt file.** Its 64-identity parts are slots: `ISEL#WORD` is `ISEL#SLOT`. `ISEL#BANK`, a view, is unchanged.
- **ELF and C ABI.**
  - The TCB, TLS descriptor, frame record and stack row words are slots.
  - The low 64-bit word of a 128-bit value is its low 64 bits.
  - A relocation's data word is a data field, matching the relocations already described as "in a 32-bit field".
- English "words" (`data_formats.tex`, "a name in words") and the size W in instruction and error code texts are unchanged.

Decided by the user: word only for W; slot for the trigger and interrupt-file parts ("트리거 슬롯이랑 인터럽트 파일의 64비트는 슬롯"); the ABI too; field for the relocation's data word. The trigger's own name, trigger, is the builder's, so that its parts can be slots.

## Options considered

The trigger's parts:

| Criterion | `data_registers` | `banks` | `slots`, with the trigger renamed |
|---|---|---|---|
| Precedent | RISC-V trigger data registers, Arm value and control registers | Bedrock's own `DTRSEL#BANK` | Bedrock's slots of records and arrays |
| Clash | The register kind | The user context bank and the interrupt file's view | None, once a trigger slot is a trigger |
| YAML | One key | One key and three item keys | One file name, one key, three field names |

The relocation's place in data:

| Criterion | data slot | data | data field |
|---|---|---|---|
| Agrees with | GOT slots | `places: [data]` | Relocations already described "in a 32-bit field" |
| Text | Word swap | The definition sentence is restructured | Word swap |
