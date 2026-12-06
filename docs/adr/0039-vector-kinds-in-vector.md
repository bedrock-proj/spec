# 0039. VECTOR's fixed `address` and payload `displacement` move to VECTOR

Status: Accepted
Date: 2026-12-06
Source: Conversation of 2026-12-06 (session b32f3130, messages 453–1199, where this was ADR-1)

## Context

The design gave the fixed `kind: address` branch and the payload `kind: displacement` branch to VECTOR. They were in `bedrock.isa`, so the base `InstructionDeclaration` accepted these VECTOR keys and FP's payload union accepted `displacement`. Only VECTOR instructions use them (2 places each); VECTORFP does not, and uses only the FP key `fflags` (30 places).

## Decision

The two branches move to VECTOR. The base form's open frame takes `FixedT` as well as `PayloadT`; VECTOR has closed form and instruction classes; `displacement` leaves FP's payload union. VECTOR instructions are read with VECTOR's types; VECTORFP was to keep being read with FP's types.

Decided by the user (A).

## Options considered

| Criterion | A. Move to VECTOR | C. Keep in the base |
|---|---|---|
| Complexity | Medium: the base form frame also takes `FixedT`; VECTOR gets closed form and instruction classes | None |
| Cost | 2 new files, 2 moved, 3 changed, 3–4 tests | One line of the design |
| Scalability | Extensions add branches the same way as FP's payload | Extension keys keep entering the base |
| Reading | The path says whose it is | No way to notice a base file accepting VECTOR keys |

A B option, a VECTORFP engine merging FP and VECTOR by mixins, was dropped because VECTORFP did not use VECTOR's branches, so no code would use the merge.

## Consequences

- Amended by 0033: the branches stay VECTOR's (design §6), but the fixed and payload `kind` became type parameters of one record each (commit 439120d92), and VECTORFP closes the open frames itself with both FP's and VECTOR's words rather than being read with FP's types.
