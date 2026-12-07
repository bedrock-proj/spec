# 0055. The framings are invariants

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, instruction and EA form)

## Context

`isa/opcode_space.yaml` wrote the extrashort and short opcode spaces in `spaces`, each with its framing in `header`. It wrote the extended framing, `header: "11LLLL"`, with `length`, `class_bits` and the five extended opcode spaces under `classed`. An instruction form names its opcode space as `isa/opcode_space#<name>`, so one place pointed at records of two types. Every opcode space is a fixed number of bytes from byte 0; the framing or a range of class values selects it.

## Decision

- The three framings are invariants of the engine, not data: `0` gives the encoded length 1, `10` the encoded length 2, and `11LLLL` the encoded length that `L` gives. The length rule of `11LLLL` is the one `length` wrote: the field `L`, base 3, and the invalid value 15.
- The seven opcode spaces are one map collection, `spaces`. A space has `bytes` and, for an extended instruction, `classes` (its class values); the custom space has `custom: true`.
- A space without `classes` is the space of the framing whose encoded length is its `bytes`. An extrashort or short instruction has no payload and no padding, so its opcode space is the whole instruction. Each of the framings `0` and `10` has exactly one such space.
- `class_bits` stays in the YAML as a key of the root.
- The YAML was reopened for this change; no sentence was added. The names of the opcode spaces are unchanged.

Decided by the user: the opcode spaces are not split ("opcode_space랑 classed는 나뉘면 안 됐었던 거임"); the extended framing as an invariant ("11LLLL을 불변식으로"), with its length rule ("length도 빼야 할 듯") and the extrashort and short headers ("extrashort랑 short header도"), without `class_bits`; a space and its framing joined by `bytes` ("적용"). The builder proposed the join by `bytes` after the user rejected a `framing` word key and the engine naming the spaces.

## Options considered

How a space without `classes` finds its framing:

| Criterion | `bytes` | A `framing` word key | The engine names the spaces |
|---|---|---|---|
| YAML | `header` removed | `header` becomes `framing: extrashort` and so on, on all seven | `header` removed |
| Engine | The framings and their encoded lengths | The framings as words | `EXTRASHORT` and `SHORT` as strings (0053) |
| New names | None | `framing`, `extrashort`, `short`, `extended` | None |

What the invariant covers:

| Criterion | The header only | The header and `length` | The header, `length` and `class_bits` |
|---|---|---|---|
| YAML | `length` and `class_bits` move to the root | `class_bits` moves to the root | `classed` goes entirely |
| Engine constants | The framing | The framing and the length rule | The framing, the length rule and the class width |
