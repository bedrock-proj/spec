# 0040. Step 2 checks a file and the names inside it

Status: Accepted
Date: 2026-12-06
Source: Engine structure design ("Load scope", §5, non-goals); conversation of 2026-12-06 (session a37913f7, messages 423–633 and 915)

## Context

Reading one declaration file can stop at its shape, go on to the names looked up inside the same file, or resolve references into other files. The last needs other files read with it.

## Decision

Step 2, reading one file:

- checks keys (unknown keys rejected), value types and fixed words;
- parses reference strings (`isa/…`, `elf/…`, `c/abi/…`, `#member.member`) into references without checking what they point at;
- checks that the names looked up in the same file exist: instruction root `operands` (D7, D9), form field `letter` (D12), duplicate operands in one form (D8), a page table descriptor's layout (D14), size `sets` into `sizes`, properties `bits_of`, exactly one plt form without `selector` (D17), and any other inventory lookup that stays in the same file.

Anything that needs another file is step 3, the node tree (0043): reference paths, `flags` names (D10), `table` values (D11), C types (D15), expanding state record slots and checking the expanded names for duplicates (D13), and merging an extension's declaration into the base's.

Reading a declaration also reads its child files (0042). Each file is checked as above, on its own.

Decided by the user (option B).

## Options considered

| Criterion | A. Shape only | B. Up to names in the same file | C. Into other files |
|---|---|---|---|
| Work | Check keys, types and words; parse references | A, plus check that names looked up in the same file exist | B, plus resolve references against other files |
| Names in the same file | Next step | Checked | Checked |
| Checks done with one file | Yes | Yes | No |
| A typo such as `{dts}` in `syntax` is caught | Next step | At load | At load |

## Consequences

- D13 expansion was first listed in this step and then moved to the next one, since it needs another file's collection members and order.
- Where a same-file check reports its failure is 0041.
