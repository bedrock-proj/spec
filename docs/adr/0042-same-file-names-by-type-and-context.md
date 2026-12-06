# 0042. Same-file names are checked by their type and the validation context

Status: Accepted
Date: 2026-12-06
Source: Conversation of 2026-12-06 (session 27bc2151, messages 2165–2258)

## Context

Step 2 checks that the names a file looks up in itself exist (0035). The key one is the instruction root `operands` (D7): about six thousand places name an operand, three or four levels below the root (form `fields`, `fixed`, `payload` and their `width`, `syntax` placeholders, `repcc_observes`, `overlaps` and `sums`, `flags` `condition`, `aliases`, and VECTOR fixed `base`, `index`, `displacement`, `stride`). Other checks stay within one record: letters against the encoding or pattern (D6, D12), duplicate operands in a form (D8), `computed` (D9), an alias operand being a table field (D11), and descriptor, `root_level`, size `sets` and properties `bits_of` names (D14, D22). The current YAML passes all of them, except that two variants of EA `EXT` do not use field letter `d`.

## Decision

A place that names something in the same file is a type of its own: `Annotated[str, AfterValidator(fn)]` for "a name of the root's `operands`". The root's before-validator puts the operand names into pydantic's validation context, and each such place checks itself against them. A check that stays within one record is that record's after-validator.

A spike confirmed that the error location is the place itself (`('forms', 0, 'fixed', 1, 'operand')`). Without a context the check is skipped, so `load` always passes one.

Decided by the user (B).

## Options considered

| Criterion | A. An after-validator on the record that has the names | B. Name places as a type, with the validation context |
|---|---|---|
| How | The instruction root's `model_validator(mode="after")` walks the forms | The inventory's "name (root `operands`)" is one `Annotated[str, AfterValidator]` type; the root's before-validator puts the operand names into the context and each place checks itself |
| One to one with the inventory | The checks gather at the root | One to one with the inventory's "name (where to look)" types |
| Error location | The instruction root, the path only in the message | The place itself (`forms.0.fixed.1.operand`, confirmed by a spike) |
| Extension keys (VECTOR `base` and so on) | VECTOR's closed class adds a validator, and VECTORFP must call it again: one more place to write twice | VECTOR's fixed uses the type; VECTORFP uses VECTOR's fixed and has nothing to do |
| Risk | Uses documented features only | Changes the context dict during validation; pydantic's documentation shows only passing a context in and reading it, so a version change may break it; `model_validate` without a context skips the check |

A check function run after loading (C) was left out for the reasons 0033 gives: a model that skipped the check can exist, and every class needs its check wired in.

## Consequences

- The design, plan and implementation of step 2 follow this record.
- The context use is not shown in pydantic's documentation; a pydantic version change may break it.
- Proposed with this, not yet decided: the EA letter rule "every variant's letters are fields, and every field letter appears in some variant", which the `EXT` form needs.
