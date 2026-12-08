# 0079. An encoding's codes are values of declared fields

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (encodings as bit strings)

## Context

A table entry's `encoding` (0058) and a register's `encoding` and `encoding_base` were integers. Writing a binary code as a decimal number passes it through one more encoding. A table declares the width of each of its fields with `bits`, but a register group named its fields only with `notation` (`single: Rn`, `pair: PAIRn`) and gave no width, and the control registers declared no width at all: RDCR and WRCR read the selector as a payload with `bytes: 2`.

## Decision

- A code that an item's encoding gives a field is a value of that field (`FieldValue`, 0084), checked against the field's `bits`: a table entry's `encoding` (size, condition code, memory order, FP float condition, FP size) and a register's `encoding` and `encoding_base`. Each is `Map<TableField<Item>, FieldValue>`. These codes go into instruction bits, so they are written in binary with as many digits as the field's `bits` (0084).
- A register group declares the fields of its registers' encodings with `fields`, the table's field declaration (`ListCollection<TableField<Register>>`), in place of `notation`: GENERAL `Rn` 4 bits and `PAIRn` 3; SEGMENT `SREG` 3; FP FLOAT `Fn` 4 and `FPAIRn` 3; VECTOR PREDICATE `Pn` 4; VECTOR VECTOR `Vn` 5. A register writes its code in a field of its group: `encoding: {SREG: 0b000}`; a template register writes the code of its first number: `encoding_base: {Rn: 0b0000}`.
- `isa/control_registers/control_register.yaml` is a record, `ControlRegisters`, with `fields` (`selector`, 16 bits) and `registers`, the names that were its list (0080). A control register writes `encoding: {selector: 0b…}`. CFI's file of the same name is its addition, with `registers` only.
- RDCR and WRCR take the selector in their opcode space: they are in EXTRALONG, and the selector is a layout field `kind: control_register` (`ControlRegisterField`, with `operand`) of 16 letters. The payload kind `control_register` is gone. Their codes, `11111100000011` and `11111100000100` after the framing, are placeholders until the opcode spaces are put in order.
- The last stage of step 3 checks that each code fits in its field's `bits`. A `control_register` layout field's letters are not checked against the selector's `bits`: no reference joins RDCR's and WRCR's field to the control registers' `fields`, and its 16 letters are seen where they are written.
- `Field<Item>` keeps its place in `table`: it is a field of the encoding of `Item`s, in a table or beside a collection.
- The YAML was reopened for these changes; no sentence was added. The documents print the field names and are unchanged.

Not changed:

- An EA profile's `compact_bits` gives the width of a field that an instruction declares (`kind: ea`); it is not a field of the profile. Exposing the EA operand as a field is for the nodes.
- The opcode space's `class_bits` is the width of the class value in the header, part of the header's layout, not an item's code.
- A register group's `width` is the width of a register's value. A layout field's width is its number of letters.

Decided by the user: every encoding's width declared and checked (2026-12-07), its codes written in binary (0084); the scope of the register groups and the control registers ("레지스터까지"); the field declaration in the group, and the control registers' file declares `fields` as a table does ("fields: 아까 table에서 가져와 그게 필드 선언이야"); `notation` becomes that declaration ("노테이션이 아니라 필드 선언으로 다뤘어야 됐네"); the documents do not change; the opcode space is not a field ("opcode_space는 … 다르잖아"); the EA profile is left for the nodes ("나중에 노드에서 field처럼 쓰일 수 있도록 노출할 일이지 여기서 할 일은 아닌듯"); no check of a `control_register` field's letters against the selector's `bits` ("검사 빼기", 2026-12-08); the list file itself becomes the record (B, "B로 가면 되잖아 왜 파일을 더 만들어"); RDCR and WRCR move to another opcode space (C, "ㅇㅇ C로 ㄱㄱ"), with codes picked for now ("인코딩은 걍 대충 집어넣으셈 나중에 정리 한번 할 거임").

The builder's calls: the field name `selector`, the word the documents use; the type name `ControlRegisters`; the letter `c`; the two codes; the field widths, from the registers each group has; the table encodings in this change, since their widths were already declared.

## Options considered

Whether a `control_register` field's letters are checked against the selector's `bits` (the user chose not to, 2026-12-08):

| Criterion | No check | The form field names the selector field by reference |
|---|---|---|
| YAML | Unchanged | A key on RDCR's and WRCR's field |
| A field with a different number of letters | Not caught | Caught |
| Engine | Nothing | A key on the form field type and a check |


Where the control registers' fields are declared:

| Criterion | A. A new file beside the list | B. The list file becomes a record with `fields` and `registers` | C. A new file for the selector only |
|---|---|---|---|
| Files | One more | None more | One more |
| Engine | A module child | A directory collection whose names are under a key (0080) | A module child |

How RDCR and WRCR take the selector:

| Criterion | B. A payload without `bytes` | C. A layout field in EXTRALONG |
|---|---|---|
| Instruction length | 5 bytes | 5 bytes |
| Where 16 is written | The field declaration | The field declaration, and the letters, checked against it |
| YAML | `bytes` removed from two forms | Two forms rewritten |
| Engine | `bytes` removed from the payload | The payload kind removed, a layout field kind added |
| The ISA | Unchanged | Two new codes; two MEDIUM codes freed |

## Consequences

- The real data reads with these types; no failure was added.
- The codes of RDCR and WRCR are to be settled when the opcode spaces are put in order.
