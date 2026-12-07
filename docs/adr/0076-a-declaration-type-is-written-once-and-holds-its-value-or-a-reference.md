# 0076. A declaration type is written once and holds its value or a reference

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, stage 2 reading)

## Context

A place that takes a `T` also takes a reference to something that yields a `T`, for value types and declaration types alike: `width: !ref …/size#MAX_VLEN` is an integer place, `layout: !ref …/formats/SEGMENT` a layout place, and a register slot takes a register's name. A field is written `T`, never `Reference<T>`, so `T` itself must hold either. The declaration crate has 144 declaration types, 22 of them generic. Each type also needs its addition (0071) and its reading impls, and a generic type's parameters need the bounds those impls ask for.

## Decision

- A declaration type is written once, as its literal form, under `#[declaration]`, an attribute macro of the engine's own. It gives out:
  - an enum under the type's name with two branches, `Literal(<Name>Literal)` and `Reference(Reference<<Name>>)`;
  - the literal form under the name with `Literal` after it;
  - for a record, its addition under the name with `Addition` after it (0071);
  - the reading impls (`FromYaml`, and `FromFields` for a record), `Augmentable`, and `Declaration` when the type has a file.
- `Reference<Target>`'s parameter is the declaration type of what it points at. It holds the path and the place it was read at.
- Every type parameter of a declaration type is bounded by `Declared` only. What reading needs is bounded on the reading impls, so a type that holds a declaration type does not repeat those bounds.
- Reading a place:
  - a `!ref` scalar is a reference by path (0033);
  - an untagged scalar at a record place, or at a place chosen by a tag key, is a reference by name, looked up from the base its place gives (0061, 0075);
  - anything else is the literal form.
- A value type whose literal is one scalar (`Integer`, `FieldValue`, `Boolean`, `Letter`, `BitPattern`, LaTeX and math text) takes `#[declaration(scalar)]`: its literal's reading is written by hand, and the macro gives out the enum and the reference branch.
- A value's addition is `Nothing`, an enum with no branches: a fragment that writes a value fails (0071).
- A directory collection's key defaults to `Name`, the name of the item's directory.

Decided by the user: the macro rewrites the type ("C가 나을듯", "ㄱㄱ"); the literal form's name is the type's name with `Literal` joined, not a submodule `literal::<Name>` ("이어 붙이기로 ㄱㄱ"). The builder's calls: the names `Literal`, `Reference`, `<Name>Addition`, `Declared`, `Nothing`, `Name` and `scalar`; bounding only `Declared` on type parameters; an untagged scalar at a record place being a name; `u64` for an integer's value.

## Options considered

| Criterion | A. An enum and a literal type written by hand for each type | B. One generic `Value<Body>` and an alias for each type | C. `#[declaration]` rewrites the type |
|---|---|---|---|
| Types written by hand | An enum and a literal for every record | A body and an alias | The type as it is, one |
| The type in the source is the real type | Yes | Through the alias | No; the macro's output |
| Bounds of the 22 generic types | Where clauses by hand | Where clauses by hand | Given by the macro |
| New shared types | None | `Value<Body>` | None |
| Kind of macro | derive | derive | attribute macro |

## Consequences

- The isa and extension crates convert their types to `#[declaration]`.
- A place's literal is read only through the `Literal` branch; a reference's content is read through the tree after pass 2 (0046).
