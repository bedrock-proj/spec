# 0091. Every declaration keeps the place it was read at

Status: Accepted
Date: 2026-12-08
Source: Conversation of 2026-12-08 (session 7d0d527c, step 3 task 7 review)

## Context

A declaration is the AST of one file (0042), and each declaration type is a kind of AST node: records, values (`Name`, `Letter`, `Integer`, …), collections and enums. A compiler's AST node keeps the span it was read from. Here only `Reference<Target>` kept its place (0076); every other declaration dropped the place step 2 read it at.

Step 3 fails at places that are not references: a listed extension with no addition fails in its `extension.yaml` (0043), a fragment pattern's `0` or `1`, a name an augment repeats, a flags letter or slot name that resolves to nothing, and the checks across files. With no place kept, the first implementation of the extension pairing built one: it joined a sibling's directory with a file name and read the file again from disk, which 0042 forbids.

## Decision

The user decided:

- Every declaration keeps the place it was read at, by default ("자기가 들고 있는 상태는 계속 가지고 있어야 하는 게 맞지 않음 기본적으로?", "모든 선언이 간직").
- A declaration is an AST node, and a word an enum chooses (`computed` in `flags.write`) is a leaf: each word variant holds its place (`Write::Computed(Place)`). The enum stays one type ("variant마다 place 쪽이 맞아 보이긴 하는데, 그 Declaration은 AST에서의 노드라고 생각하고 진행하고 있는 거 맞음?", "그렇게 진행").

- Each bit of a bit pattern is a leaf and keeps the place of its character (`Bit::One(Place)`), so a later module's `1` in a joined layout's pattern fails at that character (0092) ("비트마다 자리").
- A character's place is found without YAML's rules: the text read is compared with the scalar's own source. When it equals the whole source of the scalar, or that source less one character at each end, each character's place is its position there; otherwise (an escape, a doubled quote, a block or folded scalar) each character takes the scalar's place. No valid YAML form is refused ("1로 해": over a scalar place with the bit's index, and over the engine applying YAML's quoting rules itself).
- A placeholder in format text (`{size}` in `syntax`) is a leaf too and keeps the place of its characters, so a name that resolves to nothing fails there ("자리표시자마다 자리").
- A node path keeps the place of each name a directory joins to it (the key's place), and a path that is already taken fails at the place of its last name, for base items and for added items alike (2026-12-08, step 3 task 8: "이름 자리, 한 규칙").

The builder's calls:

- The place is the YAML node the declaration was read from: a record's mapping, a file's record its whole root, a value's scalar, a collection's sequence or mapping.
- `#[declaration]` gives a record a private `place` field, filled when it is read, and the getter `place()`. A word variant holds a `Place`; a variant that holds a record has its record's place. A referable type's literal and its reference each keep their own.
- The hand-written value and collection types hold a `place` field of their own.
- One trait in `bedrock_declaration`, `Located`, gives `place(&self) -> &Place` for every declaration type, so generic code (a collection's items, a step 3 failure) reads a place without knowing the type.
- A declaration with no file of its own (`isa/`, a module's directory, 0042) read no YAML and has no place. Its type says so where it is declared, `#[declaration(root)]`, since a record read from a file may also hold only children.
- A place is not part of a value's meaning: nothing compares or hashes declarations by place.
- A step 3 failure takes its place from the declaration it is about. It never builds one from paths or files.

## Options considered

Which declarations keep a place (the user chose A):

| Criterion | A. Every declaration | B. Only those step 3 fails at |
|---|---|---|
| Rule | One: what was read keeps its place | A type gains a place when a failure needs it; the list grows task by task |
| Code changed | `#[declaration]` for every record and enum; each value and collection type | The types in the list only |
| Room to infer a place | None | Again, wherever a type was left out |
| Memory | One `Place` per declaration: a shared `Arc` source and a span | Less |

Where a word enum keeps its place (the user chose A):

| Criterion | A. Each word variant holds a `Place` | B. A struct wraps the enum |
|---|---|---|
| Types | One, as now | Two for each enum (`Write` and `WriteWord`) |
| Matching | `Write::Computed(_)` | `write.word()` then `WriteWord::Computed` |
| Agrees with "a declaration is an AST node" | Yes; the word is a leaf with its span | One node split into two types |

Where a bit pattern's bits keep their places (the user chose A):

| Criterion | A. Each bit keeps its character's place | B. The pattern keeps one place |
|---|---|---|
| A failure points at | The one wrong character | The whole pattern; the message names the bit |
| Change | Reading works out each character's span | None |
| Memory | Up to 64 places a pattern | As now |
| As an AST | Each bit is a leaf | The pattern scalar is the leaf |

## Consequences

- A listed extension with no addition fails at the place of its `extension.yaml` record (0043).
- No step 3 failure is placeless except where step 2 read nothing.
- `Reference<Target>` keeps the place it already had; `Located` covers it too.

Where a repeated node path fails (the user chose A on 2026-12-08):

| Criterion | A. At its last name, one rule | B. At its last name only while joining additions | C. At the declaration, as before |
|---|---|---|---|
| A failure points at | The name that repeats, in the list file | The name while joining; the item's file otherwise | The repeated item's file, offset 0 |
| Rules for one failure | One | Two, and a joining flag in the builder | One |
| Change | `Segments` keeps each name's place; the `Directory` walk passes it | As A, and the flag | None |
