# 0072. A register names a shared format with `format`

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, bit layout)

## Context

A register's `layout` held either its own layout (`{pattern, fields}`) or a reference to a format: 16 registers, the 11 segment control registers and the 5 segment registers, wrote `layout: !ref isa/registers/formats/SEGMENT`. A format is a record of its own with a `title`, a `description`, a `layout` and TeX of its own; the prose uses it as the shape of a value (POP and LJMP check a value as a `SEGMENT`), and several registers share it. A reference's place has the type of its target (0046), so the `layout` place had to hold a layout and a format side by side.

## Decision

- A register that has a shared format names it with `format: !ref <format>`. `layout` holds only the register's own layout.
- The 16 registers write `format` in place of `layout`. A format keeps its `title`, `description` and `layout`.

Decided by the user: a place that holds a layout and a record that holds a layout side by side breaks the levels of the types ("타입 시스템의 위계를 무너뜨리는 짓"); both keys, `layout` and `format` ("layout이랑 format 둘 다 두는 안으로 가자").

## Options considered

| Criterion | A. `layout` holds a layout or a format | B. `layout: !ref …/SEGMENT#layout` | C. `format: !ref …/SEGMENT` | D. A copy of the layout in each register | U1. `format` only; an inline format has a title and a description | U2. `format` only; a format's title and description optional |
|---|---|---|---|---|---|---|
| Levels of the types | Broken: a layout and a format at one place | Kept | Kept | Kept | Kept | Kept |
| New concept | An enum | A member named by a key (0043), a key-to-field map (0054) | None | None | None | None |
| YAML | None | 16 references | 16 keys | 16 copies; formats removed | 16 keys and 19 layouts moved | 16 keys and 19 layouts moved |
| New prose | None | None | None | None | 19 titles and descriptions | None |
| `Format` | Strict | Strict | Strict | Removed | Strict | Loose |

Sail (`register UCS : SEGMENT`) and SystemRDL (a `reg` type and its instances) also let a register name its type rather than hold it in its layout.

## Consequences

- `Register` has `format: Option<Format>` beside `layout: Option<BitLayout>`.
- The YAML, frozen, was reopened for the 16 edits and is frozen again after them.
