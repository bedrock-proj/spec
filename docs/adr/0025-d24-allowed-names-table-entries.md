# 0025. D24: `allowed` names table entries

Status: Accepted
Date: 2026-12-06
Source: Inventory D24 and its application notes; conversation of 2026-12-06 (session 7c7c439f, messages 3162–3365)

## Context

An instruction field's `allowed` and `excluded` were written two ways in the same place. Size fields mostly used names (`[W, L, Q]`, `B`), but 5 (PPACKHI, PPACKLO, PUNPKHI, PUNPKLO, VREVBYTE) used encoding numbers (`{start: 1, end: 3}`). Table fields used numbers in `allowed` (condition codes `{start: 2, end: 15}`, memory order `{0..4}`), while `excluded` and an alias `value` (D11) used names (`[F]`).

## Decision

`allowed` of size and table fields names entries of the `table`, as `excluded` and an alias `value` do. A range `{start, end}` is a range of names in the table's order, as a register range is. The 27 places written as encoding numbers (size 7, condition codes 20) become names; the range and list shapes stay.

Decided by the user (names, the builder's recommendation).

## Options considered

| Criterion | Names | Numbers | Unchanged, told apart by shape |
|---|---|---|---|
| YAML | About 38 places (5 size numbers, 33 table `allowed`) | About 23 size name lists and REPcc's `excluded` | None |
| One basis | Yes, with `excluded` and aliases | No: alias `value` (D11) stays a name | No: one place, two meanings |
| Reading | Names | The table must be consulted | An integer is an encoding, a string a name |

## Consequences

- Step 3 checks that an instruction field with a `table` takes only names of that table in `allowed`, `excluded` and the `value` of an alias of its operand, and that a range runs in table order; `allowed` written as numbers on such a field fails. An EA form field's `allowed` is checked the same way.
- Applied to the YAML on 2026-12-06 together with D25: 40 `allowed` places changed (27 to names, 13 removed). For every changed field, the names resolved through the table give the same set of numbers as before (the table as a whole where removed); keys other than `allowed` are unchanged. Both parsers read the same values from the changed files.
