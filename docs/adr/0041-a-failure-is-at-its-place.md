# 0041. A same-file check fails at its place

Status: Accepted
Date: 2026-12-06
Source: Conversation of 2026-12-06 (session 27bc2151, messages 2165–2258)

## Context

Step 2 checks that the names a file looks up in itself exist (0040). The key one is the instruction root `operands` (D7): about six thousand places name an operand, three or four levels below the root (form `fields`, `fixed`, `payload` and their `width`, `syntax` placeholders, `repcc_observes`, `overlaps` and `sums`, `flags` `condition`, `aliases`, and VECTOR fixed `base`, `index`, `displacement`, `stride`). Other checks stay within one record: letters against the encoding or pattern (D6, D12), duplicate operands in a form (D8), `computed` (D9), an alias operand being a table field (D11), and descriptor, `root_level`, size `sets` and properties `bits_of` names (D14, D22). The current YAML passes all of them, except that two variants of EA `EXT` do not use field letter `d`.

## Decision

A place that names something in the same file checks itself against the names it looks up, and its failure is at that place (`forms.0.fixed.1.operand`), not at the instruction root. A check that stays within one record fails at that record.

Decided by the user (B).

## Options considered

| Criterion | A. The record that has the names checks them | B. Each name place checks itself |
|---|---|---|
| One to one with the inventory | The checks gather at the root | One to one with the inventory's "name (where to look)" types |
| Error location | The instruction root, the path only in the message | The place itself (`forms.0.fixed.1.operand`) |

## Consequences

- The design, plan and implementation of step 2 follow this record.
- The EA letter rule was decided in 0028.
