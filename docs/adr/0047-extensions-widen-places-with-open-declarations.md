# 0047. Extensions widen places with open declarations

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (session c7c8f8f5), design approved 2026-12-07

## Context

The base's types reject extension keys and words, and an extension's types take only its own and those of the extensions in its `depends` (0037). Two places take more words or branches in an extension than in the base: EA form `kind` and the `payload` items. A table field's entries are references to any type that is an `Entry`, so an extension's table takes no parameter (0077). Two records take more keys in an extension: the instruction root (FP's `fflags` in FP, FPTRANSA and VECTORFP; FPTRANSA's `accuracy_contract`) and an entry of FP's size table (`format`). VECTORFP takes exactly the keys and words of FP and VECTOR (0037). An extension crate depends on the base crate, never the reverse (0044).

## Decision

A place an extension widens is opened in an open declaration:

- The word place is a type parameter whose default is the base's word enum: `ea::profile::form::Form<Kind = isa::Kind>`.
- The records on the way from the file's root to that place take the parameter too: instruction → form → payload, and EA profile → form. Records off that way are not opened (0037).
- A record an extension adds keys to takes a parameter `Keys`, read flattened into the record (`#[yaml(flatten)]`) and `()` in the base: `Instruction<…, Keys = ()>`, `Size<Keys = ()>`. An extension closes it with a record of its own keys; an extension that depends on another takes that one's keys too.
- An extension closes a word parameter with a word enum of its own, which wraps the base's words instead of writing them again: `fp::Kind { Base(isa::Kind), FloatImmediate }`.
- VECTORFP takes the words and keys of both FP and VECTOR. VECTOR widens no place (0068), so VECTORFP's types are FP's. A test checks that the keys and words it takes are exactly those of FP and VECTOR.
- An extension crate does not change the base.

Decided by the user: open declarations; extension keys as a flattened parameter ("A: flatten 매개변수"). The rest of this record is the design the user approved on 2026-12-07.

The builder's calls: the parameter name `Keys`, from 0037's "extensions add keys to base records".

## Options considered

| Criterion | Open declarations | A closed declaration for each module, whole |
|---|---|---|
| Field lists | Written once, in the base | Copied once for each module |
| A mismatch between modules | Cannot happen: one field list | Caught only by tests |

How an extension adds keys to a base record:

| Criterion | A. A flattened `Keys` parameter | C. An empty place in the base (`fflags: Option<Fflags>`, the base's `Fflags` taking no value) |
|---|---|---|
| 0037: the base knows no extension | Kept | Broken: the base names `fflags`, `accuracy_contract` and `format` |
| A new extension key | Only the extension crate changes | The base changes too |
| Parameters | One on the instruction root and one on the size entry | None |
| Derive | A `flatten` attribute | None |
| Type parameters | On the records from the file's root to a widened place | None |

## Consequences

- The base crate never names an extension's word.
