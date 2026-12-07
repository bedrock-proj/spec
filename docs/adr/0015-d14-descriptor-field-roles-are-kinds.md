# 0015. D14: A page table descriptor marks its fields' roles with `kind`

Status: Accepted
Date: 2026-12-07
Source: Inventory D14; conversation of 2026-12-07 (Rust declaration types, page_table)

## Context

Each context layout (cpuid index, event frame, state record, the page table's linear address) marks what a field is for with a `kind` word on that field. The page table descriptors did not. LEAF had `selector: {field: T, value: 0}` and `frame: PFN`, and TABLE had `selector: {field: T, value: 1}` and `next_table: NEXT_TABLE`. These keys named fields of the descriptor's own layout. `selector.field` named its field by letter, and `frame` and `next_table` named theirs by field name. TeX refers to the fields by name (`isa/page_table#LEAF.PFN`, `isa/page_table#TABLE.NEXT_TABLE`).

## Decision

A descriptor layout's field takes a `kind` word for its role:
- `selector` for the field whose value selects the descriptor;
- `frame` for the leaf's physical frame number;
- `next_table` for the next table's base address.

Other descriptor fields have no `kind`. A descriptor's `selector` is the integer its selector field holds. The descriptor keys `frame` and `next_table` are removed. The YAML was reopened for `isa/page_table.yaml` only: four `kind` lines were added, the two `selector` maps became integers, and `frame` and `next_table` were deleted. No text was added.

Decided by the user (option B).

## Options considered

| Criterion | A. Keep the keys and look `selector.field` up by name | B. `kind` words mark the roles |
|---|---|---|
| YAML | Unchanged; the freeze is kept | Two descriptors change; the freeze is reopened for one file |
| New text | None | None; words only |
| How a field is named | By name everywhere | Not named in a descriptor; only `root_level` names a field |
| Agrees with other context layouts | No; only descriptors name fields by keys | Yes; every context layout marks roles with `kind` |
| Engine types | A selector record and two field references | `selector` is an integer and the layout takes a kind |
| TeX | Unchanged | Unchanged; field names are kept |
