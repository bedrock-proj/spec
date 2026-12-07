# 0074. A table field gives a payload's length

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, instruction payload)

## Context

A payload item has `bytes` (0005). In 14 groups of forms of 14 instructions, the forms of a group were the same except for the payload's `bytes` and the bits that selected it, and those bits were the bits of a size table: VGATHER and VSCATTER with a displacement (1, 2, 4, 8 bytes: `SIZE_BWLQ`); CMPJcc and TESTJcc (1, 2: `SIZE_BW`); FPCALL, PCALL, CALL, FCALL, JMP, CALLcc, Jcc, and ADD and SUB with a `Q` size and `SP` (2, 4: no table had these bits); VDUP with an immediate, whose fixed size was the payload's length too (1, 2, 4, 8: `SIZE_BWLQ`). The 8-byte displacement of VGATHER and VSCATTER had `signed: false` and the others `signed: true`. A size merged into a table field (0067) has no length of a payload. An assembly line could not write the length of a payload; the assembler chose the shortest. A floating-point immediate was written as a floating constant, as `!` and an integer literal for an encoding, or as `!`, a size name and an integer literal for a payload of another format (`FADD.D !S0x7FFFFFFF, F1`).

## Decision

- A table field may have `payload: <operand>` in place of or beside `operand`: the entry that the bits select gives the `bytes` of that operand's payload. Such a payload item has no `bytes`. VDUP's field has both: `z: {operand: size, payload: src, kind: table, table: SIZE_BWLQ}`.
- The 14 groups are merged as in 0067: 34 forms become 14. The field takes the first free letter of `z`, `y`, `x`. The displacements of VGATHER and VSCATTER are `signed: true`.
- `isa/size.yaml` has the field `SIZE_WL` (1 bit: W 0, L 1).
- In assembly, a payload operand may be followed by `!` and a size name: the length of the payload, or the format of a floating-point payload. Without it the assembler selects the shortest encoding. A disassembler writes it when the payload is longer than the shortest that takes the value.
- A floating-point immediate is a C floating constant (it has a `.` or an exponent) for a value, or an integer literal for an encoding. `!` before a literal is gone: `FADD.D 0x7FFFFFFF!S, F1`.
- Types: `TableField` has `operand` and `payload`, both `Option<Operand>`; `DisplacementPayload` and `ImmediatePayload` have `bytes: Option<Integer>`. The CPUID index payload keeps `bytes` required; the control register selector is a layout field (0079).

Decided by the user: a field gives the payload's length ("명령 자체의 크기와 무관한 페이로드 크기에 대해서 필드로 지정하는 방법 없음?"), a size after the operand in assembly ("displacement 뒤에 size specifier 받으면 됨"), which may be left out, written with `!` after the token so that B, W, L and Q fit too ("!하고 사이즈 지정자 넣는 걸 토큰 뒤로 빼서"), an integer literal as an encoding and a value told by its point ("소수점인지로 판단하게"), and the whole plan ("A로 하자 앞 얘기도 승임"). The builder's calls: the key name `payload`, `SIZE_WL`, the letters, and `signed: true` for the 8-byte displacements.

## Options considered

| Criterion | Merge with a `payload` table field | Keep a form for each length |
|---|---|---|
| YAML | 14 groups become one form each; `SIZE_WL` added | None |
| Ways to write a length chosen by bits | One, a table field, as for a size (0067) | Two |
| Assembly | A line can write the length (`!L`) | A line cannot write the length |
| New keys or types | `payload` on a table field; `bytes` optional on two payload kinds | None |

| Criterion | `!` and a size after the operand | A size placeholder in the syntax line (`{target}.{size}`) | `!` and a format before an integer literal (as before) |
|---|---|---|---|
| Left out | Nothing remains | The `.` remains | Nothing remains |
| Symbol names | `!` is not in a name | `.` is in a name | `!` is not in a name |
| Sizes | B, W, L, Q, H, S, D | Those of the field's table | Formats only, for a floating-point literal |

## Consequences

- The merged forms encode exactly what the old ones did; each expands back to them (checked for the 14 instructions).
- `isa/chapters/instruction_reference.tex` (Instruction Statements, Expressions and Literals) and `isa/chapters/encoding.tex` (Assembly Length) say the `!` size and the literals.
