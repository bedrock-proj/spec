# 0052. Method names

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (session c7c8f8f5), design approved 2026-12-07

## Context

The design names the methods of its traits and types (`read_yaml`, `resolve`, `augmented`, `of`). No rule said how a method is named.

## Decision

- A method without arguments that only gives a value it holds is a noun: `children()`, `path()`.
- A method that does work is a verb: `read_yaml`.
- A question starts with `is_`.
- A method that returns a new value is a past participle: `augmented`.
- A constructor that makes a value from another is `of`: a node is made from its declaration by `of`.

Decided by the user.

The builder's calls: none in this record.

## Options considered

| Criterion | Nouns, verbs, `is_` and past participles | Verbs throughout (`get_children`) |
|---|---|---|
| Rust convention | Follows it | Goes against it |

## Consequences

- A getter is never named `get_…`.
