# 0043. EA variants encode every field of their form; `EXT` is split

Status: Accepted
Date: 2026-12-06
Source: Design "2단계: 같은 파일 안 이름 확인" (working document); conversation of 2026-12-06 (session 10ca558c); commits 499e36416, 6445721a2

## Context

Step 2 checks an EA form's variant letters against its fields (0042). `EXT` (EA, FEA, VEA) had one field `d` and four variants, two of which (`0110100`, `0111100`) have no `d`; a variant without `d` is an encoding that has no displacement payload. U-084 made `EXT` one form with a descriptor byte count and a displacement width per variant, and 0003 kept it so: an EA field may be used by only some of its variants. Of 73 EA forms, only the three `EXT` forms have variant letters that differ from their field letters. 0042 left the rule proposed, not decided.

## Decision

Every variant of an EA form encodes exactly the form's field letters (rule A), and an EA form's after-validator checks it.

`EXT` is split in EA, FEA and VEA alike:

| | `EXT` (no displacement) | `EXTDISP` (displacement, new) |
|---|---|---|
| `title` | `Extended-Descriptor Escape` | `Extended-Descriptor Displaced Escape` |
| `description` | `Extended descriptor bytes follow.` | `Extended descriptor bytes follow, then the displacement this encoding selects.` |
| `fields` | None | The former `d` field |
| `variants` | `0110100` (1), `0111100` (2) | `01100dd` (1), `01110dd` (2) |

Each list file names `EXTDISP` right after `EXT`. The 10 relocations that named `isa/ea/EA/EXT` name `isa/ea/EA/EXTDISP`. The 6 TeX references to `EXT`, in the effective address chapters of the base, FP and VECTOR, add a reference to `EXTDISP`.

This partly reverses U-084 (EXT as one form), D1's "EXT stays one form" and the line in 0003's Consequences. A check by the builder found this after the choice; the builder told the user, who kept E. The user approved the titles, descriptions and TeX wording.

Decided by the user (E with rule A, then 가). The builder first proposed B; the user rejected it because a letter dropped from a variant passes silently, and the builder then laid out B, D and E.

## Options considered

The variant letter rule:

| Criterion | A. Each variant's letters = the field letters | B. Variant letters ⊆ fields, and each field is in some variant | C. Variant letters ⊆ fields | D. A variant lists the fields it lacks | E. Split `EXT` into a form with displacement and one without |
|---|---|---|---|---|---|
| A letter dropped from a variant | Caught | Passes | Passes | Caught | Caught (with rule A) |
| Current YAML | The three `EXT` forms fail | Passes | Passes | 6 lines added | 3 forms added, references changed |

The names after the split:

| Criterion | 가. `EXT` (none) + `EXTDISP` (with) | 나. `EXT` (with) + a new name (none) |
|---|---|---|
| Existing naming (`GPR`/`GPRDISP`) | Fits | A `NODISP` shape appears |
| The 10 relocations | Changed to `EXTDISP` | Unchanged |

## Consequences

- EA forms went from 73 to 76. PyYAML and ruamel read the same values from the changed files, and the four variants before the split and after it are the same in encoding and `descriptor_bytes`.
- The inventory records the split as D27, and D1 points to it.
- The variant check compares sets, so two fields with one letter would pass it; 0045 adds that check.
