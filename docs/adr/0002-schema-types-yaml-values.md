# 0002. The schema, not YAML tags, types the values

Status: Superseded by 0053
Date: 2026-12-06
Source: YAML schema inventory (header); conversation of 2026-12-06 (session 6e17efab, messages 521–651)

## Context

The YAML declarations do not say which strings are references and which are fixed words. The same key can hold both: `width` holds `size` in one place and `isa/size#Q` in another, and the file alone does not tell them apart. The YAML had been frozen.

## Decision

The YAML stays frozen. The engine's schema says, for every place in every kind of YAML file, what type its value has: a reference (and what it points to and where its lookup starts), a fixed word, a set, a layout, and so on. Values are distinguished by the schema and by their shape, not by tags in the YAML.

The schema inventory records every place and its type.

Decided by the user. The user first chose tags (B), then changed to the schema (A), because whether a value is a reference can be generated from the schema anyway.

## Options considered

| Criterion | A. Keep the YAML frozen; the engine's schema marks the types | B. Unfreeze the YAML and mark references with YAML tags (`width: !ref isa/size#Q`) |
|---|---|---|
| YAML files changed | None | All 874 |
| Freeze | Kept | Reversed |
| Schema | Must list hundreds of places; a check that rejects keys the schema does not name is required, since YAML and schema can drift | Still needed for structure (layouts, sets); smaller but not gone |
| Reading a file alone | Does not tell whether a value is a reference | Does |
| Where the judgment lives | In one place, the engine | Not recorded |

ruamel.yaml and PyYAML can both attach a reading function to a tag (option B).

## Consequences

- Every model rejects keys it does not name (0029).
- The schema decisions D1–D26 (0003–0028) were made while writing the inventory, place by place.
- `repcc_observes` is the one place where shape does not tell the branches apart; D9 (0011) settles it.
