# 0025. D23: `max_align_t` returns INDIRECT

Status: Accepted
Date: 2026-12-06
Source: Inventory D23 and its application notes; conversation of 2026-12-06 (session 7c7c439f, messages 3000–3038)

## Context

`max_align_t` in `c/abi/types.yaml` had no `return_class`, the only type without one. Its return class depends on how C defines it, which the specification does not say. It has its own entry in `types`, not an alias of another type; GCC and Clang define it as a structure in `stddef.h`.

## Decision

`max_align_t`'s `return_class` is `c/abi/registers/return#INDIRECT`. As a type of its own and a structure, it falls under the argument classification's INDIRECT ("A structure, …"). Every entry of `types` now has a `return_class`.

Decided by the user (INDIRECT, the builder's recommendation).

## Options considered

| Criterion | INDIRECT | GENERAL_PAIR |
|---|---|---|
| What `max_align_t` is | A structure | A typedef of `_Float128` or `__int128` (16 bytes, alignment 16) |
| Fits the data | Yes: it has its own entry, not an alias | Better as an alias of that type, removing its own entry |
| Basis | calling_convention.tex "INDIRECT: A structure, …"; GCC and Clang | Size and alignment match |

Either way the YAML changes by one line.

## Consequences

- Applied to the YAML on 2026-12-06: one line added. Both parsers read the same values from the file.
