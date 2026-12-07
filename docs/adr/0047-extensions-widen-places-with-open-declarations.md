# 0047. Extensions widen places with open declarations

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (session c7c8f8f5), design approved 2026-12-07

## Context

The base's types reject extension keys and words, and an extension's types take only its own and those of the extensions in its `depends` (0037). Four places take more words or branches in an extension than in the base: register `role`, EA form `kind`, fixed and payload `kind`, and size `bytes`. VECTORFP takes exactly the keys and words of FP and VECTOR (0037). An extension crate depends on the base crate, never the reverse (0044).

## Decision

A place an extension widens is opened in an open declaration:

- The word place is a type parameter whose default is the base's word enum: `register::Declaration<Role = isa::Role>`.
- The records on the way from the file's root to that place take the parameter too: instruction → form → fixed and payload; size → a `sizes` item. Records off that way are not opened (0037).
- An extension closes the parameter with a word enum of its own, which wraps the base's words instead of writing them again: `fp::Role { Base(isa::Role), Fflags }`.
- VECTORFP closes it with an enum that takes the words of both FP and VECTOR. A test checks that the keys and words it takes are exactly those of FP and VECTOR.
- An extension crate does not change the base.

Decided by the user: open declarations. The rest of this record is the design the user approved on 2026-12-07.

The builder's calls: none in this record.

## Options considered

| Criterion | Open declarations | A closed declaration for each module, whole |
|---|---|---|
| Field lists | Written once, in the base | Copied once for each module |
| A mismatch between modules | Cannot happen: one field list | Caught only by tests |
| Type parameters | On the records from the file's root to a widened place | None |

## Consequences

- A base word added later reaches every extension through its `Base` variant.
- The base crate never names an extension's word.
