# 0060. An operand's role is apart from its encoding

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, instruction and EA form)

## Context

An operand item's `kind` said two things at once. `size` and `table` said what the operand is; `register`, `ea`, `immediate`, `register_pair` and `relative_target` said how a form encodes it. EA fields also had `role` (`value`, `address`, `control_target`), which says what the operand is. One operand is often encoded differently by different forms: AND's `dst` is a register in two forms and an EA in four. Of the 627 operands used by more than one form, `kind` differed in 275. `width` and `group` were written in every form that used the operand.

A relative target is the address of the instruction plus a signed displacement (`JMP/instruction.tex`). `fixed` items had a `kind` that named the key holding the fixed value (`size` with `size:`, `register` with `register:`, `value` with `value:`, `address` with the address keys), except `next_instruction`.

## Decision

- A root operand is a record: `description`, `role`, and `group` and `width` when they hold for the operand in every form.
  - `role` is `value`, `address`, `control_target` or `size`. Every one of the 1128 operands has one, and it is the same in every form.
  - `width` is at the root when every item of the operand has the same `width` (578 operands); otherwise each item keeps its own.
  - `group` is at the root when every item that has a `group` has the same one (736 operands); it is the group of the operand where a form encodes it as a register. Otherwise each item keeps its own.
  - Each of these keys is at the root or in the items, never both.
- An item's `kind` says only how its form encodes the operand.
  - Field: `register`, `register_pair`, `ea`, `immediate`, `table` (a code of a table field, 0058) or `displacement`. A size field is `kind: table`; its operand has `role: size`.
  - Payload: `immediate`, `displacement`, `float_constant`, `control_register` or `cpuid_index`.
  - A `fixed` item has no `kind`, since the form fixes the value and encodes nothing. Its key says what it is fixed to (0038): `size`, `register`, `value`, or `next_instruction: true` (REPcc's `body`).
- A relative target is `kind: displacement`, `signed: true` and `base`, a reference to the register that the displacement is added to (`isa/registers/SPECIAL/PC`, 23 places). A displacement inside a gather or scatter address (VECTOR, 0066) has no `base`.
- An EA form field with `kind: size` is `kind: table` with `role: size`.
- The YAML was reopened for these changes; no sentence was added.

Decided by the user: splitting `kind` with `role` ("kind를 나누는 게 맞음 role로?", "그게 맞겠다"); the attributes that survive at the root as the root operand ("루트로 빠져도 살아남는 속성만 빼서"), each attribute at the root or in the items ("있으면 다 있고 없으면 다 없는 거지"), `group` at the root for the register forms ("가로 ㄱㄱ"); a relative target as a displacement with its base register as a reference ("displacement로 두고 기준 레지스터를 레퍼런스로"); `fixed` with no `kind` ("kind 대신 role에서 끝나는"), with `next_instruction` as a key ("body는 키로"). The role of each `kind` word and `width` at the root are the builder's, which the user accepted.

## Options considered

What the root operand holds:

| Criterion | Only `description` | Every attribute of the operand | The attributes that hold in every form |
|---|---|---|---|
| Operands it fits | All | 315 of the 627 shared ones | All |
| Repetition in forms | Every attribute | None where it fits; the rest are defined per form | Only what differs by form |

How a relative target says its base:

| Criterion | `relative` as a `kind` word | An invariant of `role: control_target` | EA's `address` record | `displacement` with a `base` register reference |
|---|---|---|---|---|
| Other bases (SP, any register) | No | No | Yes, register or field | Yes, register |
| New names | `relative` | None | None | `base` on a field or payload item |

`group` of an operand that some forms encode as an EA:

| Criterion | At the root: the group when encoded as a register | In each register item |
|---|---|---|
| Repetition | None | Once per register form |
| Every form has it | No; EA and immediate forms do not use it | Yes |

## Consequences

- The payload `kind: displacement` is the base's: base relative targets use it.
- An ELF relocation's `places` names an operand by its encoding word: the seven that named `relative_target` name `displacement`.
- Step 2 checks that the items of an operand have no key that its root record has.
