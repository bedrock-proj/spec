# 0076. A declaration type is written once, and a referable one holds its value or a reference

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, stage 2 reading)

## Context

Some places point at a `T` declared elsewhere: a register slot takes a register's name, `size: !ref isa/size#Q` an entry of the size table, `return_class: …` a class of `c/abi/registers/return.yaml`. A place that takes a value or a reference is written `T` (0051), so such a `T` must hold either its value or a reference. The crates have 193 declaration types. Of them, 26 have a place that points at one declared elsewhere; the others are values (`Integer`, `Latex`…), word enums, parts of their owner (`BitLayout`, a form field's kinds), list records and file roots, or have names that appear only where they are defined (`Table`, `ConditionCode`, `Helper`). Giving those a reference branch let a `!ref` at their places read as a reference to the place's own type: C ABI's `load: [access, !ref isa/instructions/AFENCE]` read its `!ref` as a `Reference<Step>`, not as `Step::Instruction`. Each type also needs its addition (0071) and its reading impls, and a generic type's parameters need the bounds those impls ask for.

## Decision

- A type is referable when some place in the declarations means "that very `T`, declared elsewhere". A type whose name appears only where it is defined is not. The 26 referable types take `#[declaration(referable)]`:
  - engine: `LayoutField`, `EnumeratedValue`, a table's `Field`, `Range`;
  - ISA: `Register`, `Group`, `Operand`, `Extension`, an EA form's `Field`, `Size`, `MemoryOrder`, a data format's `Format`, `Event`, `ErrorCode`, `FrameType`, `Leaf`, `Space`, `Record`, a record's `Slot`, `DescribedSlot`, a linear address's `Field`;
  - C ABI: a return `Class`, `Type`;
  - ELF: `Property`, `Bit`, `Relocation`.
- A declaration type is written once, as its literal form, under `#[declaration]`, an attribute macro of the engine's own. It gives out:
  - for a referable type, an enum under the type's name with two branches, `Literal(<Name>Literal)` and `Reference(Reference<<Name>>)`, and the literal form under the name with `Literal` after it;
  - for any other type, the literal form under the type's name;
  - for a record, its addition under the name with `Addition` after it (0071);
  - the reading impls (`FromYaml`, and `FromFields` for a record), `Augmentable`, and `Declaration` when the type has a file.
- `Reference<Target>`'s parameter is the declaration type of what it points at. It holds the path and the place it was read at.
- Every type parameter of a declaration type is bounded by `Declared` only. What reading needs is bounded on the reading impls, so a type that holds a declaration type does not repeat those bounds.
- Reading a referable type's place:
  - a `!ref` scalar is a reference by path (0033);
  - an untagged scalar at a record place, or at a place chosen by a tag key, is a reference by name, looked up from the base its place gives (0061, 0075);
  - anything else is the literal form.
- At any other type's place a `!ref` is not read as a reference to that type: it fails, or goes to the branch that holds a reference to another type (0077).
- A place that takes only a reference holds `Reference<…>`; a place that takes a value or a reference holds `T`. Places of the first kind: an extension's `depends` (`Set<Reference<Extension>>`), an ELF property's `bits_of` (`Reference<Property>`), a presence field's `slots` (`Set<Reference<Slot>>`) and a place that takes any of several types (0077): an EA field's `profile` (`Reference<dyn AnyProfile>`) and `excluded` (`Set<Reference<dyn AnyForm>>`), whose profile may be of any module's kind (FP's instructions point at both `isa/ea/EA` and FP's `FEA`), and CFI's landing `instructions` (`Set<Reference<dyn AnyInstruction>>`). No place takes an instruction, an EA profile or an EA form as a value or a reference, so those types are not referable. A type's own place inside it is always of the first kind: the specification never defines an extension inside another's `depends`, and the walks of 0088 could not bound a type that holds its own literal.
- A shorthand record (0077) is not referable: a `!ref` there is its fields' value.
- A value type whose literal is one scalar (`Integer`, `FieldValue`, `Boolean`, `Letter`, `BitPattern`, LaTeX and math text) takes `#[declaration(scalar)]`: its literal's reading is written by hand. No value type is referable.
- A value's addition is `Nothing`, an enum with no branches: an addition that writes a value fails (0071).
- A directory collection's key defaults to `Name`, the name of the item's directory.

Decided by the user: the macro rewrites the type ("C가 나을듯", "ㄱㄱ"); the literal form's name is the type's name with `Literal` joined, not a submodule `literal::<Name>` ("이어 붙이기로 ㄱㄱ"); a type takes a reference only when its meaning asks for one ("그 타입의 뜻을 생각하고 얘가 참조를 받아야 하는가 아닌가 기준을 가지고 구분해서 붙여"); a type that takes none is its literal form under its own name ("나 1"); a place that takes only a reference holds `Reference<T>`, one that takes both holds `T` ("참조만 받으려면 Reference<Declaration>, 둘 다 받으려면 그냥 Declaration", "ㄱㄱ"); an EA field's `profile` and `excluded` and CFI's landing `instructions` point through `dyn AnyProfile`, `dyn AnyForm` and `dyn AnyInstruction`, and `Instruction`, `Profile` and the EA `Form` are not referable ("그렇게 바꾸기"). The builder's calls: the names `Literal`, `Reference`, `<Name>Addition`, `Declared`, `Nothing`, `Name`, `scalar` and `referable`; the 26 referable types; bounding only `Declared` on type parameters; an untagged scalar at a record place being a name; `u64` for an integer's value.

## Options considered

| Criterion | A. An enum and a literal type written by hand for each type | B. One generic `Value<Body>` and an alias for each type | C. `#[declaration]` rewrites the type |
|---|---|---|---|
| Types written by hand | An enum and a literal for every record | A body and an alias | The type as it is, one |
| The type in the source is the real type | Yes | Through the alias | No; the macro's output |
| Bounds of the 22 generic types | Where clauses by hand | Where clauses by hand | Given by the macro |
| New shared types | None | `Value<Body>` | None |
| Kind of macro | derive | derive | attribute macro |

Which types take a reference:

| Criterion | Every type | Only types with a path (nodes and named members) | By meaning: a place points at one declared elsewhere |
|---|---|---|---|
| A `!ref` at a place of another type | Read as a reference to the place's own type (`Step`) | Read as a reference where the type has a path | Fails, or goes to the branch of the type it points at |
| `Paths` and `Fill` in the node tree (0089) | For all 193 types | For each type with a path | For the 26 |
| Marked by hand | Nothing | The types with a path | The 26 |

What a type that takes no reference is:

| Criterion | Its literal form under its own name | An enum with one `Literal` branch |
|---|---|---|
| Meaning | Nothing to wrap, so no wrapper | A branch that means nothing |
| Code changed | About 49 lines that named `<Name>Literal`: the scalar impls and the tests | None |

## Consequences

- The isa and extension crates convert their types to `#[declaration]`.
- A referable type's literal is read only through the `Literal` branch; a reference's content is read through the tree after pass 2 (0046).
