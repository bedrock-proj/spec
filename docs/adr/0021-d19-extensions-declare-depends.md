# 0021. D19: An extension lists the extensions it depends on

Status: Accepted
Date: 2026-12-06
Source: Inventory D19 and its application notes; conversation of 2026-12-06 (session 214483d1, messages 202–277)

## Context

While choosing how an extension widens a base class, both candidate mechanisms needed the fact that VECTORFP stands on FP and VECTOR: a VECTORFP file uses FP's `fflags` and VECTOR's `tbd` together. `extension.yaml` did not record it.

## Decision

An extension's `extension.yaml` lists the extensions it directly depends on in `depends`, a list of references (`isa/extensions/FP`). The base is not listed. FPTRANSA has `depends: [isa/extensions/FP]`; VECTORFP has `depends: [isa/extensions/FP, isa/extensions/VECTOR]`. CFI, FP, VECTOR and WAIT point at no other extension and have no `depends`.

Decided by the user, who asked to reopen the YAML only to add the extension dependencies.

## Options considered

The builder named two places for the fact:

| Criterion | In the extension's engine code | A key in the YAML |
|---|---|---|
| Freeze | Kept | Reopened |

No further costs were recorded.

## Consequences

- Applied to the YAML on 2026-12-06: `depends` added to `isa/extensions/FPTRANSA/extension.yaml` and `isa/extensions/VECTORFP/extension.yaml`; the YAML was frozen again. Both parsers read the same values from both files.
- How an extension uses the dependency in the engine is 0033.
