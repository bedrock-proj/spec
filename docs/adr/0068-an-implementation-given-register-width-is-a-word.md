# 0068. An implementation-given register width is a word

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, VECTOR)

## Context

A register group's `width` is its registers' width in bits (`width: 64`). The widths of the VECTOR and PREDICATE groups are given by the implementation: MAX_VLEN bits and MAX_VLEN/8 bits. They named two entries of VECTOR's `size.yaml`, `MAX_VLEN` and `MAX_PLEN`, whose `bytes` was a record instead of a count: `{field: !ref …/cpuid/PARAMETERS#MAX_VLEN_LOG2_QUADWORDS, unit: !ref isa/size#Q}`. `bytes` no longer held a number of bytes, and `field` named where a value is read, not what it is (the exponent of a power of two). The two entries had no `encoding`, no field chose them, and only the two group widths named them. The cpuid field's description ("MAX_VLEN is $64 \times 2^{n}$ bits for a field value $n$"), its `index.tex` and the PREDICATE group's `group.tex` give the same values in prose. `reset: implementation` already writes a value that the implementation gives.

## Decision

- A group `width` is a number of bits or the word `implementation`. The VECTOR and PREDICATE groups write `width: implementation`; the prose gives the value.
- The word is the base's (0037): the base's effective address chapter already speaks of a register width the implementation gives.
- VECTOR's `size.yaml` is deleted. A size's `bytes` is a number; no extension widens it, and the size entry takes only `Keys` (0047).
- Every table now has `fields` and every size entry `encoding`; both are required.

Decided by the user: the key names were wrong from the start ("field라는 키 이름부터 이상함", "bytes가 unit이 들어오면서부터 틀린 게 돼버렸음"); the width as a word with the value in prose ("B로 ㄱㄱ"); the word in the base ("베이스에 넣고"). The builder's call: `fields` and `encoding` required.

## Options considered

| Criterion | A. Size table entries with renamed keys | B. `width: implementation` |
|---|---|---|
| YAML | Two key names in VECTOR's `size.yaml` | Two group widths; VECTOR's `size.yaml` deleted |
| Where the value is | The data and the prose | The prose |
| The size table | Holds two entries that are not operand sizes | Holds operand sizes only |
| Types | A VECTOR branch of `bytes` and its record | A group width enum in the base |
| A tool computing MAX_VLEN | From the data | From the prose; the emulator and sail are written by hand |

## Consequences

- VECTOR widens no place of the base.
