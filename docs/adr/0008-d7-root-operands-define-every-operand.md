# 0008. D7: The instruction's root `operands` define every operand

Status: Accepted
Date: 2026-12-06
Source: Inventory D7, D18 and its application notes; conversation of 2026-12-06 (session 6e17efab, messages 1291–1429)

## Context

Operands came into being in three places: a field's `name`, a key of `fixed` and a key of `payload`. Their descriptions were in the root `operands` map, which lacked `size`. In the data, no name occurred twice in one form; every name but `size` was in the root `operands`; every operand was used by some form; 745 of 778 forms used all operands and 33 used some (in-place VECTOR and VECTORFP forms, VGATHER and VSCATTER addressing forms, VMOV). The one reference into an instruction, `FMOVCR#fconst_id`, points at an operand.

## Decision

The root `operands` define the operands; a form's `operands` may also define some (0059). The items of a form's `fields`, `fixed` and `payload` point at a definition with `operand:`, and a form may use only some operands. `size` is an operand too: the 282 instructions with a `size` item get a `size` description in `operands` (D18). Every name inside a form (`syntax` placeholders, `width`, `repcc_observes`, `overlaps` and `sums`, `flags.read.condition`) is looked up by the scopes of 0059: a form's `operands`, then the root's.

Decided by the user: the root definition, with the YAML changed, and `size` as an operand (option 1).

## Options considered

Where operands are defined:

| Criterion | The root `operands` define them | Each form defines them |
|---|---|---|
| YAML | Changes: 1,714 field `name`s become `operand:`; `fixed` and `payload` change shape so their keys read as references | None |
| Fits the pattern | Yes: a field's `name` and a collection's key are definitions everywhere | No: one root key would point at same-named operands in several forms at once, neither a definition nor a reference with one target |
| Loaded shape | The instruction owns the operands; forms point at them and may use some | Each form owns its operands; root `operands` is a table matched by name |
| `FMOVCR#fconst_id` | Resolves to one operand | Points at a table entry |

How `size` is written:

| Criterion | 1. `size` is an operand | 2. `size` items have no name | 3. `name: size` beside `operand:` |
|---|---|---|---|
| YAML | 282 instructions get a `size` description; items become `operand: size` | `name: size` is removed; only `kind: size` remains | None |
| Item shape | All items have `operand:` | Operand items have `operand:`, size items nothing | Two keys, `name:` and `operand:` |
| `width: size`, `{size}` | Found by name like other operands; D2's "by kind" changes | `size` is a reserved word for the form's `kind: size` item; D2 unchanged | D2 unchanged |
| What remains | 282 descriptions to write | The operand name `size` can never be used | Two keys for items that do the same thing |

## Consequences

- Applied to the YAML on 2026-12-06. Checked after applying: every instruction field has `operand` and `letter` and no `name`; every operand reference and `syntax` placeholder is in `operands`; no operand is unused; letters and operands do not repeat within a form; field letters and the `encoding`'s letters (other than `0` and `1`) match.
- D2 (0003) now finds `size` by name.
- Step 2 checks these names in the file (0041).
