# 0037. Extensions own their words and keys

Status: Accepted
Date: 2026-12-06
Source: Engine structure design ("How an extension widens the base", §3, §6); conversation of 2026-12-06 (session a37913f7, messages 190–374; session b32f3130, messages 1188–2292; session 1c58a540, messages 1188–1695); commit ab90345cb. For VECTOR's branches: conversation of 2026-12-06 (session b32f3130, messages 453–1199, where this was ADR-1)

## Context

Extensions add keys to base records (instruction `fflags`, `accuracy_contract`; fixed `base`, `index`, `displacement`, `stride`, `scaled`; payload `values`; size `format`), add words to base places (register `role: fflags`, EA form `kind: float_immediate`, fixed `kind: address`, payload `kind: float_constant` and `displacement`), and add a branch (size `bytes: {field, unit}`). VECTORFP stands on FP and VECTOR (0020). The base must not know extensions, each extension writes its own additions in its own place, and the types should match the inventory one to one (0051).

The design gave the fixed `kind: address` branch and the payload `kind: displacement` branch to VECTOR. They were in the base, so the base instruction accepted these VECTOR words and FP's payload accepted `displacement`. Only VECTOR instructions use them (2 places each); VECTORFP does not, and uses only the FP key `fflags` (30 places).

## Decision

- Ownership follows the concept: a base concept that an extension happens to use first is the base's (`forms[].implicit`, `forms[].required_cpuid`, `tbd`, state record presence fields); a concept only that extension has is the extension's.
- The base's types reject extension keys and words; an extension's types take only its own and those of the extensions it depends on. No separate check function: a file that breaks ownership fails when it is read.
- The base knows no extension; an extension knows only the extensions in its `depends`.
- VECTORFP takes exactly the keys and words of FP and VECTOR. A test checks it.
- The fixed `kind: address` branch and the payload `kind: displacement` branch are VECTOR's. The base rejects them, and FP's payload takes no `displacement`. VECTOR instructions are read with VECTOR's types.

How a type takes the words and keys of its module is 0047.

Decided by the user: the test of VECTORFP's keys and words; VECTOR's branches move to VECTOR (A). Which concepts the base owns was the builder's recommendation, which the user accepted.

## Options considered

Where VECTOR's fixed `address` and payload `displacement` belong:

| Criterion | A. Move to VECTOR | C. Keep in the base |
|---|---|---|
| Scalability | Extensions add branches the same way as FP's payload | Extension keys keep entering the base |
| Reading | The path says whose it is | No way to notice a base file accepting VECTOR keys |

## Consequences

- When FP or VECTOR adds a key or word, VECTORFP must be changed too; the test catches a missed one.
