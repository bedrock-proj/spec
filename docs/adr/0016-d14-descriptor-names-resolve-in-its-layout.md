# 0016. D14: A page table descriptor's names resolve in its own layout

Status: Accepted
Date: 2026-12-06
Source: Inventory D14; conversation of 2026-12-06 (session 828cb3c3, messages 582–594)

## Context

In `isa/page_table.yaml`, descriptor LEAF has `selector: {field: T, value: 0}` and `frame: PFN`; TABLE has `selector: {field: T, value: 1}` and `next_table: NEXT_TABLE`. `T` is in both layouts, so a lookup from the page table's root finds two; `PFN` and `NEXT_TABLE` are in one each. All four point at a field of their own descriptor's layout. `T` is both the letter and the name.

## Decision

`selector.field`, `frame` and `next_table` are looked up in the same descriptor's layout fields. `selector.field` is read as a letter (D12). The YAML is unchanged.

Decided by the user (option 1).

## Options considered

| Criterion | 1. The same descriptor | 2. Full paths in the YAML |
|---|---|---|
| YAML | None | 4 places (`frame: isa/page_table#LEAF.PFN`) |
| Schema | "A field of this descriptor's layout" | An ordinary reference |
| Loader checks | The field is in its own layout | The path resolves |
| Can point at another descriptor's field by mistake | No | Yes; the loader would have to prevent it |
| Freeze | Kept | Reopens page_table |

## Consequences

- A same-file check (0042).
