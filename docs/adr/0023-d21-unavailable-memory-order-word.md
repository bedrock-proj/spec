# 0023. D21: `unavailable` marks an operation a memory order cannot do

Status: Accepted
Date: 2026-12-06
Source: Inventory D21 and its application notes; conversation of 2026-12-06 (session 7c7c439f, messages 794–934)

## Context

The user asked to tell apart the YAML's `none` and `null` and merge them if they meant the same. The YAML had `null` in 5 places, all in `c/abi/memory_order.yaml` (`consume.store`, `acquire.store`, `release.load`, `acq_rel.load`, `acq_rel.store`), meaning that the operation cannot be done with that order, as in C. In the same file `fence: []` means the operation can be done and emits no instruction. `NONE` appears as the name of value 0 of the error codes' ACCESS field, an enumerated value of the specification.

## Decision

The C ABI `memory_order`'s `load` and `store` write "this operation cannot be done with this order" as the word `unavailable` instead of `null`. The empty list `[]` keeps its different meaning. The error code value `NONE` is unrelated.

Decided by the user, who said `null` there is unintuitive and suggested `unavailable`.

## Options considered

These were not laid out as options: the builder kept `null` (message 849) and the user proposed `unavailable` (message 861); the row "Reads as" is from the builder's report after the change (message 934).

| Criterion | Keep `null` | The word `unavailable` |
|---|---|---|
| YAML | None | 5 places |
| Reads as | "No value"; does not say the operation cannot be done | The operation cannot be done with this order |

## Consequences

- Applied to the YAML on 2026-12-06: no `null` is left in the YAML. Both parsers read the same values from the file.
- The engine reads the place as `Literal["unavailable"]` or a sequence.
- The only reader of the file is a `\BedrockFragment` in `c/abi/chapters/c_memory_model.tex`; its output was not checked.
