# 0065. An autoupdate writes only its direction

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, instruction and EA form)

## Context

An EA form's address component can update its register: `update: post_inc` or `update: pre_dec` (36 places in EA, FEA and VEA). An earlier version of the data also gave each profile the amounts its updates move a register by (`update: {base: scale, index: one}` in EA and FEA; VEA `vlen_bytes` and `element_count`, commit 4a944296b). The current data has no amounts.

## Decision

- An address component writes only the direction of its update (`post_inc`, `pre_dec`). No profile or form declares an amount.
- The amount is fixed by the architecture for each profile, as the earlier data gave it:
  - EA and FEA: a base register moves by the scale, the interpretation width in bytes; an index register moves by one.
  - VEA: a base register moves by VLEN/8 bytes, one vector register; an index register moves by the element count.

Decided by the user: the amount is not written ("사이즈 증감하는 스텝은 걍 숨기기로 했었지"), base by the size and index by one ("index는 1씩, base는 사이즈 단위로 자동"), the VEA amounts of the earlier data ("예전 데이터가 맞음"), recorded here ("ADR로 남김").

## Options considered

| Criterion | Each profile declares its amounts | Only the direction |
|---|---|---|
| YAML | `update: {base, index}` on each profile | `update` word on the component only |
| Where the amount is | The data | The architecture's rule |

## Consequences

- The EA types have no place for an amount.
- The effective address chapter (`isa/chapters/effective_address.tex`) and the VEA section (`isa/extensions/VECTOR/chapters/effective_address.tex`) state the amounts; they no longer name an Update line of each form (user: "규칙으로 바꾸기").
