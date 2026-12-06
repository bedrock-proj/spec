# 0024. D22: The page table writes the linear address once

Status: Accepted
Date: 2026-12-06
Source: Inventory D22 and its application notes; conversation of 2026-12-06 (session 7c7c439f, messages 2064–2471)

## Context

`isa/page_table.yaml` had a `levels` list (`[{name: L4}, …]`) and, per format, a `va_layout` whose fields came in two shapes: `{name, letter, kind: sign|offset, description}` and `{level: L3, letter: c}` with no name or description. The second shape did not fit the common layout field. SIGN and OFFSET were written twice with the same descriptions (LA45 and LA56); level widths were written again in every format's pattern although the text says every level below the root is the same in every format; a format's `name` repeated its selector's value name. The built document (tables 8-1 and 8-2, the walk figures) shows format, `PTCR.TT` value, root level, level names, order and index bit positions; the SIGN and OFFSET description sentences appear nowhere in it.

## Decision

The page table writes the linear address once, as one layout (`linear_address`) for the widest format (LA56): fields SIGN (`kind: sign`), L4 to L1 (`kind: index`) and OFFSET (`kind: offset`), each with `name`, `letter` and `kind` and no description. A format only chooses its `root_level`; the index bits of levels above the root fall into SIGN in that format (the canonical rule). The `levels` list, per-format `va_layout`, the `{level, letter}` fields and the two unused SIGN and OFFSET sentences are removed. The meaning is unchanged; only the way it is written changes. TeX references (`isa/page_table#L1`, `#LA45`) stay, resolving a layout field as a member of the node that has the layout, as for `PTCR#TT`.

Decided by the user, who liked C but set it aside because it adds a second way to say what a layout says, pointed to the built document, said the meaning had hardly changed and only its way of being written kept changing, and approved this shape.

## Options considered

The builder first offered two engine-only answers for the `{level, letter}` field: a common supertype with only a letter (one more common type; later code cannot assume a name and description), or a separate `va_layout` model inside page_table (common types untouched; common layout checks written twice). The user asked to settle the schema instead. Then:

| Criterion | A. YAML unchanged, engine handles it | B. Formats only say what each letter is | C. Widths in `levels` once, formats pick the root level |
|---|---|---|---|
| Two field shapes | Handled in the engine | Solved | Solved |
| SIGN and OFFSET written twice | Remains | Solved (once at the root) | Solved |
| Level widths repeated per format | Remains | Remains | Solved |
| `levels` as one-key maps | Remains | Solved | Solved |
| New shape | None | A `letters` map only page_table has | `bits:` numbers; the engine computes the layout and must read the address width (64) from somewhere |

None of A to C makes a new sentence.

D, after C was set aside: the widest linear address as one common layout and `root_level` per format. It solves all four, with widths written only in the pattern. Its remaining cost was that the common layout field requires a description and the four index fields had none: the user would write them (new sentences), or the index fields go without one and the common layout bound is lowered to a letter-only supertype. After the built document showed the descriptions were used nowhere, the choice was between dropping them from the index fields only or from every linear address field; the adopted shape drops all of them.

## Consequences

- Applied to the YAML on 2026-12-06. Both parsers read the same values; `descriptors` is unchanged; in each format, the layout with the levels above the root put into SIGN is bit for bit the old `va_layout`, and `root_level` is the old first level.
- The engine first split the common layout field into a name-and-letter type and a described subtype for this; that is replaced by 0041, where the linear address field is a record of its own.
- Checking that `root_level` names an index field is a same-file check (0042).
