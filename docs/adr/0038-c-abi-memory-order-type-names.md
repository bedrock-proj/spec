# 0038. The C ABI memory order types are named for C lowering

Status: Accepted
Date: 2026-12-06
Source: Conversation of 2026-12-06 (session b32f3130, messages 1188–1199, where this was ADR-4)

## Context

The ISA's `MemoryOrderDeclaration` is the memory order enumeration. The C ABI's `MemoryOrderDeclaration` was how C memory orders are lowered. The same name meant different things, against the rule that a name alone says what a type is.

## Decision

The C ABI file type is `CMemoryOrdersDeclaration` and its item `CMemoryOrderLoweringDeclaration`.

Decided by the user (B).

## Options considered

| Criterion | A. Keep the name | B. `CMemoryOrdersDeclaration`, item `CMemoryOrderLoweringDeclaration` |
|---|---|---|
| Cost | 0 | 1 file and 1 test |
| Reading | Needs an alias where the two meet in one file | The same shape as `CTypesDeclaration` and `CTypeDeclaration` in the same package |

## Consequences

- The two types no longer share a name.
